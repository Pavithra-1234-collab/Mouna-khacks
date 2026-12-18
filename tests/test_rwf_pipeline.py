import unittest

import numpy as np

from rwf_utils import (
    bgr_frame_to_rgb_sample,
    label_from_sample_key,
    prepare_rgb_sequence,
    rgb_frames_to_tensor,
)
from train_model import calculate_metrics, make_train_validation_indices


class LabelTests(unittest.TestCase):
    def test_exact_fight_and_nonfight_folder_labels(self):
        self.assertEqual(label_from_sample_key("RWF-2000/train/Fight/clip.avi"), 1)
        self.assertEqual(label_from_sample_key("RWF-2000/val/NonFight/clip.avi"), 0)

    def test_class_name_in_filename_does_not_change_folder_label(self):
        self.assertEqual(
            label_from_sample_key("RWF-2000/train/NonFight/Fight_scene.avi"),
            0,
        )

    def test_unknown_or_ambiguous_folder_is_rejected(self):
        with self.assertRaises(ValueError):
            label_from_sample_key("RWF-2000/train/Unknown/clip.avi")
        with self.assertRaises(ValueError):
            label_from_sample_key("RWF-2000/Fight/NonFight/clip.avi")


class PreprocessingTests(unittest.TestCase):
    def test_webcam_bgr_frame_is_converted_to_rgb_and_resized(self):
        bgr_blue = np.zeros((64, 80, 3), dtype=np.uint8)
        bgr_blue[:, :, 0] = 255

        rgb = bgr_frame_to_rgb_sample(bgr_blue)

        self.assertEqual(rgb.shape, (112, 112, 3))
        self.assertEqual(int(rgb[0, 0, 0]), 0)
        self.assertEqual(int(rgb[0, 0, 2]), 255)

    def test_rgb_sequence_is_32_frames_at_0_to_255_scale(self):
        rgb_red = np.zeros((112, 112, 3), dtype=np.uint8)
        rgb_red[:, :, 0] = 255
        sequence = prepare_rgb_sequence([rgb_red])
        tensor = rgb_frames_to_tensor([rgb_red])

        self.assertEqual(sequence.shape, (32, 112, 112, 3))
        self.assertEqual(tensor.shape, (1, 32, 3, 112, 112))
        self.assertEqual(float(tensor[0, 0, 0, 0, 0]), 255.0)
        self.assertEqual(float(tensor[0, 0, 1, 0, 0]), 0.0)
        self.assertTrue(np.array_equal(sequence[0], sequence[-1]))


class MetricTests(unittest.TestCase):
    def test_accuracy_precision_recall_and_confusion_matrix(self):
        metrics = calculate_metrics([0, 0, 1, 1], [0, 1, 0, 1])
        self.assertEqual(metrics["confusion_matrix"], [[1, 1], [1, 1]])
        self.assertEqual(metrics["accuracy"], 0.5)
        self.assertEqual(metrics["precision"], 0.5)
        self.assertEqual(metrics["recall"], 0.5)

    def test_stratified_holdout_contains_both_classes(self):
        labels = [0] * 10 + [1] * 10
        splits = [None] * len(labels)
        train, validation = make_train_validation_indices(
            labels,
            splits,
            validation_fraction=0.2,
            seed=1,
        )
        self.assertEqual(len(train), 16)
        self.assertEqual(len(validation), 4)
        self.assertEqual({labels[index] for index in train}, {0, 1})
        self.assertEqual({labels[index] for index in validation}, {0, 1})


if __name__ == "__main__":
    unittest.main()
