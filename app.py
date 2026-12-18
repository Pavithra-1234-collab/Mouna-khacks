import streamlit as st
import torch
import cv2
import numpy as np
import av
import threading
import time
from collections import deque
from pathlib import Path
from PIL import Image
from model import CNN_LSTM
from rwf_utils import (
    CLASS_TO_IDX,
    SAMPLE_EVERY_N,
    SEQUENCE_LENGTH,
    bgr_frame_to_rgb_sample,
    decode_sampled_frames,
    rgb_frames_to_tensor,
)
from streamlit_webrtc import VideoProcessorBase, webrtc_streamer

# Load trained model
device = "cuda" if torch.cuda.is_available() else "cpu"
model = CNN_LSTM().to(device)
corrected_checkpoint = Path("rwf2000_corrected_model.pth")
checkpoint_path = (
    corrected_checkpoint
    if corrected_checkpoint.exists()
    else Path("rwf2000_final_model.pth")
)
checkpoint = torch.load(
    checkpoint_path,
    map_location=device,
    weights_only=True,
)
checkpoint_is_validated = checkpoint_path == corrected_checkpoint
if checkpoint_is_validated:
    if checkpoint.get("class_to_idx") != CLASS_TO_IDX:
        raise ValueError("Checkpoint class mapping does not match the app")
    state_dict = checkpoint["model_state_dict"]
else:
    state_dict = checkpoint
model.load_state_dict(state_dict, strict=True)
model.eval()

def predict_video_bytes(avi_bytes):
    frames = decode_sampled_frames(avi_bytes)
    frames_tensor = rgb_frames_to_tensor(frames, device)
    with torch.inference_mode():
        probabilities = torch.softmax(model(frames_tensor), dim=1)[0].cpu().tolist()
    label = "Violence" if probabilities[1] >= probabilities[0] else "Non-Violence"
    return label, probabilities[0], probabilities[1]

# ---------- STREAMLIT UI ----------

st.set_page_config(
    page_title="Violence Detection App",  # Title in the browser tab
    page_icon="⚠",  # You can use an emoji or a local image file
    layout="centered"  # or "wide"
)

st.title("Violence Detection App")
if not checkpoint_is_validated:
    st.warning(
        "The loaded rwf2000_final_model.pth has no training-label or validation "
        "metadata. Treat its predictions as unverified until corrected training "
        "and validation produce rwf2000_corrected_model.pth."
    )

option = st.radio("Choose mode:", ["Upload Video", "Webcam Real-Time"])

if option == "Upload Video":
    uploaded_file = st.file_uploader("Upload an AVI or MP4 video", type=["avi","mp4"])
    if uploaded_file:
        st.video(uploaded_file)
        bytes_data = uploaded_file.read()
        label, non_violence_probability, violence_probability = predict_video_bytes(bytes_data)
        st.markdown(f"### Prediction: **{label}**")
        probability_columns = st.columns(2)
        probability_columns[0].metric(
            "Non-Violence probability",
            f"{non_violence_probability:.1%}",
        )
        probability_columns[1].metric(
            "Violence probability",
            f"{violence_probability:.1%}",
        )

elif option == "Webcam Real-Time":
    class VideoProcessor(VideoProcessorBase):
        def __init__(self):
            self.frames_buffer = deque(maxlen=SEQUENCE_LENGTH)
            self.frame_index = 0
            self.result_lock = threading.Lock()
            self.latest_result = None

        def recv(self, frame):
            image_bgr = frame.to_ndarray(format="bgr24")
            if self.frame_index % SAMPLE_EVERY_N == 0:
                self.frames_buffer.append(bgr_frame_to_rgb_sample(image_bgr))
                if len(self.frames_buffer) == SEQUENCE_LENGTH:
                    frames_tensor = rgb_frames_to_tensor(
                        np.stack(self.frames_buffer),
                        device,
                    )
                    with torch.inference_mode():
                        probabilities = torch.softmax(
                            model(frames_tensor),
                            dim=1,
                        )[0].cpu().tolist()
                    label = (
                        "Violence"
                        if probabilities[1] >= probabilities[0]
                        else "Non-Violence"
                    )
                    with self.result_lock:
                        self.latest_result = (
                            label,
                            probabilities[0],
                            probabilities[1],
                        )
            self.frame_index += 1

            with self.result_lock:
                result = self.latest_result
            if result is not None:
                label, non_violence_probability, violence_probability = result
                color = (0, 0, 255) if label == "Violence" else (0, 255, 0)
                cv2.putText(
                    image_bgr,
                    f"Prediction: {label}",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    color,
                    2,
                )
                cv2.putText(
                    image_bgr,
                    f"Non-Violence: {non_violence_probability:.1%}",
                    (10, 58),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (255, 255, 255),
                    2,
                )
                cv2.putText(
                    image_bgr,
                    f"Violence: {violence_probability:.1%}",
                    (10, 84),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (255, 255, 255),
                    2,
                )
            return av.VideoFrame.from_ndarray(image_bgr, format="bgr24")

    webrtc_context = webrtc_streamer(
        key="example",
        video_processor_factory=VideoProcessor,
    )
    probability_placeholder = st.empty()
    if webrtc_context.state.playing:
        while webrtc_context.state.playing:
            processor = webrtc_context.video_processor
            result = None
            if processor is not None:
                with processor.result_lock:
                    result = processor.latest_result
            if result is None:
                probability_placeholder.info(
                    "Waiting for 32 sampled frames before the first prediction."
                )
            else:
                label, non_violence_probability, violence_probability = result
                with probability_placeholder.container():
                    st.markdown(f"### Prediction: **{label}**")
                    probability_columns = st.columns(2)
                    probability_columns[0].metric(
                        "Non-Violence probability",
                        f"{non_violence_probability:.1%}",
                    )
                    probability_columns[1].metric(
                        "Violence probability",
                        f"{violence_probability:.1%}",
                    )
            time.sleep(0.25)