import torch.nn as nn
import torch.nn.functional as F


class CNNEncoder(nn.Module):
    def __init__(self, out_features=256):
        super().__init__()
        self.conv1 = nn.Conv2d(3, 16, 3, padding=1)
        self.pool = nn.MaxPool2d(2, 2)
        self.conv2 = nn.Conv2d(16, 32, 3, padding=1)
        self.conv3 = nn.Conv2d(32, 64, 3, padding=1)
        self.fc = nn.Linear(64 * 14 * 14, out_features)

    def forward(self, x):
        x = F.relu(self.conv1(x))
        x = self.pool(x)
        x = F.relu(self.conv2(x))
        x = self.pool(x)
        x = F.relu(self.conv3(x))
        x = self.pool(x)
        x = x.reshape(x.size(0), -1)
        x = self.fc(x)
        return x


class CNN_LSTM(nn.Module):
    def __init__(self, cnn_out=256, lstm_hidden=128, num_classes=2):
        super().__init__()
        self.cnn = CNNEncoder(out_features=cnn_out)
        self.lstm = nn.LSTM(
            input_size=cnn_out,
            hidden_size=lstm_hidden,
            num_layers=1,
            batch_first=True,
        )
        self.fc = nn.Linear(lstm_hidden, num_classes)

    def forward(self, x):
        batch, time, channels, height, width = x.size()
        x = x.view(batch * time, channels, height, width)
        features = self.cnn(x)
        features = features.view(batch, time, -1)
        _, (hidden, _) = self.lstm(features)
        return self.fc(hidden[-1])
