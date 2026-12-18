import argparse
import random
from collections import Counter, defaultdict
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset, Subset

from model import CNN_LSTM
from rwf_utils import (
    CLASS_TO_IDX,
    SAMPLE_EVERY_N,
    SEQUENCE_LENGTH,
    decode_sampled_frames,
    label_from_sample_key,
    sample_split_from_key,
    rgb_frames_to_tensor,
)


OUTPUT_PATH = Path("rwf2000_corrected_model.pth")


class RWF2000Dataset(Dataset):
    def __init__(self, records):
        self.records = records

    def __len__(self):
        return len(self.records)

    def __getitem__(self, index):
        path, label, _ = self.records[index]
        frames = decode_sampled_frames(path.read_bytes())
        frames_tensor = rgb_frames_to_tensor(frames).squeeze(0)
        return frames_tensor, torch.tensor(label, dtype=torch.long)


def scan_dataset(data_root):
    data_root = Path(data_root)
    if not data_root.is_dir():
        raise FileNotFoundError(
            f"Dataset directory not found: {data_root}. Expected train/Fight, "
            "train/NonFight and validation folders under this path."
        )

    records = []
    for path in data_root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in {".avi", ".mp4"}:
            continue
        key = path.relative_to(data_root).as_posix()
        split_name = sample_split_from_key(key)
        if split_name is None:
            raise ValueError(f"Video path has no exact train/val folder: {key}")
        label = label_from_sample_key(key)
        records.append((path, label, split_name))
    if not records:
        raise FileNotFoundError(f"No AVI or MP4 videos found under {data_root}")
    return records


def audit_dataset(records):
    class_counts = Counter()
    split_counts = Counter()
    for _, label, split_name in records:
        class_counts[label] += 1
        split_counts[split_name] += 1

    print("Sample class counts (0=NonFight, 1=Fight):", dict(sorted(class_counts.items())))
    print("Original folder split counts:", dict(split_counts))
    return class_counts, split_counts


def make_train_validation_indices(labels, split_names, validation_fraction=0.2, seed=42):
    official_train = [i for i, name in enumerate(split_names) if name == "train"]
    official_validation = [i for i, name in enumerate(split_names) if name == "val"]

    if official_train and official_validation:
        train_indices = official_train
        validation_indices = official_validation
        print("Using the dataset's train and val folders.")
    else:
        print("No complete official train/val pair found; using a stratified holdout.")
        grouped_indices = defaultdict(list)
        for index, label in enumerate(labels):
            grouped_indices[label].append(index)

        rng = random.Random(seed)
        train_indices = []
        validation_indices = []
        for label in sorted(CLASS_TO_IDX.values()):
            indices = grouped_indices[label][:]
            if len(indices) < 2:
                raise ValueError(
                    f"Cannot create train/validation sets: class {label} has "
                    f"only {len(indices)} sample(s)"
                )
            rng.shuffle(indices)
            validation_count = max(1, round(len(indices) * validation_fraction))
            validation_indices.extend(indices[:validation_count])
            train_indices.extend(indices[validation_count:])

    for name, indices in (
        ("training", train_indices),
        ("validation", validation_indices),
    ):
        counts = Counter(labels[index] for index in indices)
        if any(counts[label] == 0 for label in CLASS_TO_IDX.values()):
            raise ValueError(f"The {name} split does not contain both classes: {dict(counts)}")
    return train_indices, validation_indices


def calculate_metrics(targets, predictions):
    if not targets or len(targets) != len(predictions):
        raise ValueError("Targets and predictions must have the same non-zero length")

    confusion = [[0, 0], [0, 0]]
    for target, prediction in zip(targets, predictions):
        if target not in (0, 1) or prediction not in (0, 1):
            raise ValueError("Metrics require binary labels 0 and 1")
        confusion[target][prediction] += 1

    true_negative, false_positive = confusion[0]
    false_negative, true_positive = confusion[1]
    total = len(targets)
    return {
        "accuracy": (true_positive + true_negative) / total,
        "precision": (
            true_positive / (true_positive + false_positive)
            if true_positive + false_positive
            else 0.0
        ),
        "recall": (
            true_positive / (true_positive + false_negative)
            if true_positive + false_negative
            else 0.0
        ),
        "confusion_matrix": confusion,
    }


def evaluate(model, loader, device):
    model.eval()
    targets = []
    predictions = []
    with torch.inference_mode():
        for videos, labels in loader:
            logits = model(videos.to(device))
            predictions.extend(logits.argmax(dim=1).cpu().tolist())
            targets.extend(labels.tolist())
    return calculate_metrics(targets, predictions)


def train_and_evaluate(data_root, epochs=5, batch_size=4, output_path=OUTPUT_PATH):
    records = scan_dataset(data_root)
    class_counts, split_counts = audit_dataset(records)
    if any(class_counts[label] == 0 for label in CLASS_TO_IDX.values()):
        raise ValueError(
            "Training stopped: the available data must contain both Fight and "
            "NonFight samples. No one-class checkpoint will be saved."
        )

    dataset = RWF2000Dataset(records)
    train_indices, validation_indices = make_train_validation_indices(
        [record[1] for record in records],
        [record[2] for record in records],
    )
    train_loader = DataLoader(
        Subset(dataset, train_indices),
        batch_size=batch_size,
        shuffle=True,
        num_workers=0,
    )
    validation_loader = DataLoader(
        Subset(dataset, validation_indices),
        batch_size=batch_size,
        shuffle=False,
        num_workers=0,
    )

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = CNN_LSTM().to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)

    for epoch in range(epochs):
        model.train()
        running_loss = 0.0
        batches = 0
        for videos, labels in train_loader:
            videos, labels = videos.to(device), labels.to(device)
            optimizer.zero_grad()
            loss = criterion(model(videos), labels)
            loss.backward()
            optimizer.step()
            running_loss += loss.item()
            batches += 1

        metrics = evaluate(model, validation_loader, device)
        print(
            f"Epoch {epoch + 1}/{epochs} | "
            f"loss={running_loss / batches:.4f} | "
            f"validation accuracy={metrics['accuracy']:.4f} | "
            f"precision={metrics['precision']:.4f} | "
            f"recall={metrics['recall']:.4f} | "
            f"confusion={metrics['confusion_matrix']}"
        )

    checkpoint = {
        "model_state_dict": model.state_dict(),
        "class_to_idx": CLASS_TO_IDX,
        "preprocessing": {
            "color_order": "RGB",
            "frame_size": [112, 112],
            "sample_every_n_frames": SAMPLE_EVERY_N,
            "sequence_length": SEQUENCE_LENGTH,
            "pixel_range": [0, 255],
        },
        "split_counts": dict(split_counts),
        "validation_metrics": metrics,
    }
    torch.save(checkpoint, output_path)
    print(f"Saved corrected checkpoint to {output_path.resolve()}")
    return metrics


def main():
    parser = argparse.ArgumentParser(
        description="Train and validate the CNN-LSTM on a local RWF-2000 directory."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path("RWF-2000"),
        help="Directory containing train/Fight, train/NonFight, val/Fight and val/NonFight",
    )
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=4)
    args = parser.parse_args()
    return train_and_evaluate(
        args.data_dir,
        epochs=args.epochs,
        batch_size=args.batch_size,
    )


if __name__ == "__main__":
    main()
