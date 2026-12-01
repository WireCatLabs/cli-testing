### Spam / promo

| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s (4 threads) | Size | Load | Network |
|---|---|---|---|---|---|---|
| gemma+meta stacked +chat prior | 92.8 [89.6–95.6] | 0.938 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| gemma+meta stacked | 92.3 [88.7–95.5] | 0.97 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| gemma | 87.6 [83.6–91.2] | 0.918 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| gemma+meta | 86.3 [81.6–90.6] | 0.89 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| gemma+meta +chat prior | 81.6 [75.6–87.2] | 0.814 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| fasttext+meta | 81.2 [76.0–86.0] | 0.848 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| potion+meta stacked +chat prior | 80.8 [75.4–85.6] | 0.642 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| e5+meta stacked | 80.1 [75.6–84.8] | 0.824 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| e5+meta stacked +chat prior | 80.1 [74.4–84.7] | 0.724 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| fasttext+meta stacked | 79.7 [74.7–84.0] | 0.784 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| tfidf | 78.9 [74.0–83.4] | 0.744 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| blink+meta stacked +chat prior | 78.6 [73.5–84.0] | 0.673 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| e5 | 78.2 [74.0–82.3] | 0.772 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| fasttext+meta stacked +chat prior | 77.9 [72.4–83.3] | 0.669 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| potion+meta stacked | 77.9 [73.2–82.2] | 0.764 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| fasttext | 77.6 [72.0–82.9] | 0.764 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| tfidf+meta stacked +chat prior | 77.6 [72.0–83.2] | 0.593 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| potion+meta | 77.6 [72.6–82.8] | 0.721 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| tfidf+meta stacked | 77.3 [71.9–82.5] | 0.741 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| blink+meta | 77.3 [72.1–82.2] | 0.724 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| potion+meta +chat prior | 76.7 [70.9–82.2] | 0.619 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| potion | 76.5 [72.5–80.1] | 0.681 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| blink+meta stacked | 76.0 [70.7–80.8] | 0.782 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| blink+meta +chat prior | 75.1 [69.3–81.1] | 0.612 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| blink | 74.5 [69.7–79.0] | 0.667 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| tfidf+meta | 72.6 [66.5–78.3] | 0.623 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| e5+meta | 71.9 [66.2–77.8] | 0.649 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| gemma zero-shot | 71.9 [66.6–76.7] | 0.6 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| fasttext+meta +chat prior | 71.1 [64.0–76.5] | 0.807 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| tfidf+meta +chat prior | 70.9 [64.7–76.9] | 0.538 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| e5+meta +chat prior | 70.7 [64.6–76.3] | 0.559 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| gemma zero-shot, margin>0 | 69.9 [65.2–74.5] | 0.6 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| e5 zero-shot | 69.1 [64.1–74.0] | 0.506 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| meta only +chat prior | 66.1 [59.7–72.1] | 0.487 | — | — | — | n/a (no library) |
| meta only | 65.2 [59.1–70.9] | 0.53 | — | — | — | n/a (no library) |
| potion zero-shot | 61.2 [55.0–67.0] | 0.312 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| blink zero-shot | 60.1 [54.9–64.5] | 0.344 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| rules (mail score >= 3) | 58.0 [48.5–66.7] | 0.31 | — | — | — | n/a (no library) |
| potion zero-shot, margin>0 | 55.6 [51.2–59.9] | 0.312 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| blink zero-shot, margin>0 | 43.1 [38.7–47.3] | 0.344 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| e5 zero-shot, margin>0 | 42.7 [38.8–46.6] | 0.506 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |

### Automated / bot

| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s (4 threads) | Size | Load | Network |
|---|---|---|---|---|---|---|
| meta only | 96.9 [93.4–99.3] | 0.962 | — | — | — | n/a (no library) |
| tfidf+meta | 96.9 [93.1–99.3] | 0.962 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| tfidf+meta stacked | 96.9 [93.7–99.3] | 0.962 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| fasttext+meta stacked | 96.9 [93.2–99.3] | 0.964 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| e5+meta | 96.9 [93.5–99.4] | 0.962 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| e5+meta stacked | 96.9 [93.3–99.3] | 0.964 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| gemma+meta | 96.9 [93.0–99.3] | 0.963 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| potion+meta | 96.9 [93.3–99.4] | 0.962 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| potion+meta stacked | 96.9 [93.2–99.3] | 0.963 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| blink+meta | 96.9 [93.4–99.3] | 0.963 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| meta only +chat prior | 96.6 [93.0–99.2] | 0.955 | — | — | — | n/a (no library) |
| tfidf+meta +chat prior | 96.6 [93.2–99.3] | 0.955 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| tfidf+meta stacked +chat prior | 96.6 [93.0–99.3] | 0.955 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| fasttext+meta stacked +chat prior | 96.6 [92.5–99.2] | 0.956 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| e5+meta +chat prior | 96.6 [93.1–99.2] | 0.955 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| e5+meta stacked +chat prior | 96.6 [93.0–99.3] | 0.956 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| gemma+meta +chat prior | 96.6 [93.1–99.3] | 0.955 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| gemma+meta stacked +chat prior | 96.6 [93.1–99.2] | 0.96 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| potion+meta +chat prior | 96.6 [93.2–99.2] | 0.955 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| potion+meta stacked +chat prior | 96.6 [93.1–99.3] | 0.956 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| blink+meta +chat prior | 96.6 [93.0–99.3] | 0.955 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| blink+meta stacked +chat prior | 96.6 [92.9–99.2] | 0.955 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| gemma+meta stacked | 96.4 [92.8–99.1] | 0.969 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| blink+meta stacked | 96.4 [92.8–99.0] | 0.963 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| fasttext+meta | 92.4 [87.2–96.3] | 0.961 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| fasttext+meta +chat prior | 92.3 [86.8–96.3] | 0.959 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| gemma | 81.4 [74.7–86.5] | 0.76 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| rules (is_bot flag) | 76.7 [65.7–85.2] | 0.545 | — | — | — | n/a (no library) |
| tfidf | 73.7 [66.2–80.1] | 0.577 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| e5 | 72.6 [66.0–78.3] | 0.702 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| potion | 72.3 [65.8–77.8] | 0.597 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| blink | 71.8 [65.6–77.3] | 0.569 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| fasttext | 70.0 [63.5–76.4] | 0.604 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| gemma zero-shot | 62.7 [56.1–69.0] | 0.389 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| gemma zero-shot, margin>0 | 59.6 [52.4–65.8] | 0.389 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| potion zero-shot | 59.0 [54.3–63.3] | 0.305 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| e5 zero-shot | 57.0 [51.9–61.8] | 0.264 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| potion zero-shot, margin>0 | 54.1 [48.7–59.4] | 0.305 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| blink zero-shot | 53.4 [48.9–58.1] | 0.225 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| e5 zero-shot, margin>0 | 51.9 [46.1–57.7] | 0.264 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| blink zero-shot, margin>0 | 40.3 [35.6–45.2] | 0.225 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |

### Worth remembering (1-1, small groups, mail, service DMs)

| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s (4 threads) | Size | Load | Network |
|---|---|---|---|---|---|---|
| gemma | 87.6 [84.2–90.8] | 0.899 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| gemma+meta stacked | 87.3 [83.9–90.0] | 0.907 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| fasttext+meta | 85.9 [81.5–89.8] | 0.879 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| fasttext | 85.5 [81.8–88.9] | 0.853 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| gemma+meta stacked +chat prior | 84.8 [81.4–88.1] | 0.784 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| potion+meta stacked | 84.6 [80.7–88.2] | 0.857 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| tfidf | 82.6 [78.3–86.3] | 0.842 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| e5+meta stacked | 82.2 [77.6–86.1] | 0.852 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| potion | 82.1 [77.7–86.2] | 0.838 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| gemma+meta | 81.9 [78.0–85.4] | 0.842 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| blink+meta stacked | 81.9 [78.0–85.2] | 0.822 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| fasttext+meta stacked | 81.2 [77.5–84.8] | 0.826 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| e5 | 80.7 [76.4–84.7] | 0.854 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| potion+meta | 80.4 [76.4–84.0] | 0.794 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| tfidf+meta stacked | 80.1 [75.7–83.9] | 0.82 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| blink+meta | 79.3 [75.1–83.1] | 0.781 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| potion+meta stacked +chat prior | 78.9 [74.2–83.1] | 0.659 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| blink | 78.7 [74.6–82.8] | 0.757 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| tfidf+meta | 77.3 [73.1–80.9] | 0.719 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| blink+meta stacked +chat prior | 76.9 [72.5–80.6] | 0.641 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| gemma zero-shot | 76.7 [72.2–80.9] | 0.727 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| e5+meta stacked +chat prior | 76.6 [71.8–81.1] | 0.658 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| e5+meta | 76.3 [72.2–80.3] | 0.736 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| tfidf+meta stacked +chat prior | 75.6 [70.8–79.7] | 0.615 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| gemma+meta +chat prior | 75.6 [71.6–79.1] | 0.674 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| fasttext+meta stacked +chat prior | 75.4 [71.5–79.4] | 0.655 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| fasttext+meta +chat prior | 75.3 [69.7–81.0] | 0.788 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| meta only | 74.5 [70.3–78.5] | 0.655 | — | — | — | n/a (no library) |
| blink+meta +chat prior | 72.0 [67.4–76.4] | 0.602 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| potion+meta +chat prior | 71.9 [67.6–76.1] | 0.619 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| e5+meta +chat prior | 69.3 [64.5–73.4] | 0.58 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| tfidf+meta +chat prior | 68.9 [64.5–73.2] | 0.562 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| blink zero-shot | 68.0 [63.6–72.3] | 0.543 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| e5 zero-shot | 67.8 [61.7–72.9] | 0.577 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| gemma zero-shot, margin>0 | 67.0 [61.8–72.0] | 0.727 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| meta only +chat prior | 66.2 [61.3–70.4] | 0.523 | — | — | — | n/a (no library) |
| blink zero-shot, margin>0 | 61.6 [56.9–65.9] | 0.543 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| potion zero-shot | 61.5 [57.3–65.7] | 0.441 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| potion zero-shot, margin>0 | 60.1 [55.3–65.1] | 0.441 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| e5 zero-shot, margin>0 | 59.4 [54.7–63.6] | 0.577 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |

### Content type in large groups and channels (5 classes)

| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s (4 threads) | Size | Load | Network |
|---|---|---|---|---|---|---|
| gemma+meta stacked | 90.0 [85.9–94.1] | 0.955 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| gemma | 89.0 [85.1–92.6] | 0.946 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| gemma+meta stacked +chat prior | 86.9 [81.8–91.7] | 0.912 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| e5 | 81.7 [75.7–86.4] | 0.86 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| gemma+meta | 79.6 [72.0–86.0] | 0.848 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| e5+meta stacked | 78.1 [72.0–83.7] | 0.849 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| blink+meta stacked | 75.7 [70.8–79.9] | 0.81 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| gemma+meta +chat prior | 73.7 [65.6–80.1] | 0.779 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| e5+meta stacked +chat prior | 73.2 [66.1–79.7] | 0.78 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| blink+meta stacked +chat prior | 72.7 [66.2–78.4] | 0.737 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| potion+meta stacked | 72.6 [66.1–78.5] | 0.789 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| potion+meta stacked +chat prior | 69.9 [62.9–76.5] | 0.749 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| blink | 69.3 [62.8–75.9] | 0.753 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| tfidf | 68.7 [61.9–74.7] | 0.746 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| potion+meta | 68.6 [61.7–74.7] | 0.719 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| tfidf+meta stacked | 67.1 [59.5–73.4] | 0.729 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| potion | 66.8 [59.0–73.5] | 0.733 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| blink+meta | 63.7 [55.5–70.0] | 0.717 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| gemma zero-shot | 63.0 [56.0–69.2] | 0.77 | 15 | 218 MB | 5.6 s | **attempts** in 5 of 5 runs |
| tfidf+meta stacked +chat prior | 62.6 [54.7–69.8] | 0.669 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| e5+meta | 62.5 [55.2–69.5] | 0.648 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| potion+meta +chat prior | 61.0 [53.3–67.7] | 0.669 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| blink+meta +chat prior | 60.2 [52.6–67.0] | 0.661 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| tfidf+meta | 57.9 [51.2–63.6] | 0.622 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| e5+meta +chat prior | 57.1 [49.8–63.2] | 0.599 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| fasttext | 54.4 [48.7–59.2] | 0.626 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| tfidf+meta +chat prior | 53.9 [45.5–60.3] | 0.578 | 9,821 | 1 MB | 0.01 s | silent (0 of 6 runs) |
| fasttext+meta stacked | 50.8 [43.3–57.4] | 0.65 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| meta only | 49.7 [42.7–55.0] | 0.526 | — | — | — | n/a (no library) |
| potion zero-shot | 48.0 [40.2–56.1] | 0.531 | 120,875 | 531 MB | 6.7 s | silent (0 of 6 runs) |
| fasttext+meta stacked +chat prior | 47.5 [40.7–53.5] | 0.591 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| meta only +chat prior | 46.6 [39.8–51.7] | 0.503 | — | — | — | n/a (no library) |
| e5 zero-shot | 45.6 [40.3–50.9] | 0.602 | 192 | 135 MB | 1.4 s | **attempts** in 3 of 8 runs |
| fasttext+meta | 43.0 [36.8–48.5] | 0.583 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |
| blink zero-shot | 41.2 [33.9–49.0] | 0.481 | 473,271 | 268 MB | 6.2 s | silent (0 of 6 runs) |
| fasttext+meta +chat prior | 31.2 [24.5–36.9] | 0.498 | 52,785 | 401 MB | 0.15 s | silent (0 of 6 runs) |

### Useful messages a spam filter would drop (spam threshold at precision 0.95, out-of-fold)

| Contestant | Spam recall at P≥0.95 | Remember=1 messages dropped |
|---|---|---|
| gemma+meta stacked | 0.85 | 2 of 113 (1.8%) |
| gemma | 0.71 | 2 of 113 (1.8%) |
| gemma+meta | 0.59 | 2 of 113 (1.8%) |
| gemma+meta stacked +chat prior | 0.59 | 0 of 113 (0.0%) |
| fasttext+meta | 0.46 | 0 of 113 (0.0%) |
| e5 | 0.33 | 1 of 113 (0.9%) |
| blink+meta stacked | 0.32 | 1 of 113 (0.9%) |
| e5+meta stacked | 0.30 | 1 of 113 (0.9%) |
| gemma+meta +chat prior | 0.29 | 1 of 113 (0.9%) |
| fasttext+meta stacked | 0.26 | 0 of 113 (0.0%) |
| blink | 0.26 | 0 of 113 (0.0%) |
| fasttext+meta +chat prior | 0.25 | 0 of 113 (0.0%) |
| fasttext | 0.24 | 0 of 113 (0.0%) |
| potion+meta stacked | 0.18 | 1 of 113 (0.9%) |
| tfidf | 0.14 | 0 of 113 (0.0%) |
| e5+meta stacked +chat prior | 0.14 | 0 of 113 (0.0%) |
| potion | 0.13 | 0 of 113 (0.0%) |
| rules (mail score >= 3) | 0.11 | 0 of 113 (0.0%) |
| meta only +chat prior | 0.11 | 0 of 113 (0.0%) |
| tfidf+meta +chat prior | 0.11 | 0 of 113 (0.0%) |
| fasttext+meta stacked +chat prior | 0.11 | 0 of 113 (0.0%) |
| e5+meta +chat prior | 0.11 | 0 of 113 (0.0%) |
| potion+meta +chat prior | 0.11 | 0 of 113 (0.0%) |
| potion+meta stacked +chat prior | 0.11 | 0 of 113 (0.0%) |
| blink+meta +chat prior | 0.11 | 0 of 113 (0.0%) |
| blink+meta | 0.11 | 0 of 113 (0.0%) |
| blink+meta stacked +chat prior | 0.11 | 0 of 113 (0.0%) |
| potion+meta | 0.10 | 0 of 113 (0.0%) |
| meta only | 0.08 | 0 of 113 (0.0%) |
| tfidf+meta | 0.08 | 0 of 113 (0.0%) |
| tfidf+meta stacked +chat prior | 0.08 | 0 of 113 (0.0%) |
| e5+meta | 0.08 | 0 of 113 (0.0%) |
| tfidf+meta stacked | 0.07 | 0 of 113 (0.0%) |
| gemma zero-shot | 0.07 | 0 of 113 (0.0%) |
| gemma zero-shot, margin>0 | 0.07 | 0 of 113 (0.0%) |
| e5 zero-shot | 0.02 | 0 of 113 (0.0%) |
| e5 zero-shot, margin>0 | 0.02 | 0 of 113 (0.0%) |
| blink zero-shot | 0.01 | 0 of 113 (0.0%) |
| blink zero-shot, margin>0 | 0.01 | 0 of 113 (0.0%) |
| potion zero-shot | never reaches 0.95 | — |
| potion zero-shot, margin>0 | never reaches 0.95 | — |

### alt-gnome/telegram-spam (4,000-message stratified sample, text only)

| Contestant | Train synthetic → test alt-gnome: macro-F1 [CI] | PR-AUC | 5-fold within alt-gnome: macro-F1 [CI] | PR-AUC |
|---|---|---|---|---|
| gemma | 97.5 [97.0–98.0] | 0.993 | 99.5 [99.3–99.7] | 0.999 |
| e5 | 92.8 [91.9–93.6] | 0.975 | 98.9 [98.6–99.2] | 0.999 |
| fasttext | 70.2 [68.5–71.8] | 0.834 | 98.7 [98.3–99.1] | 0.998 |
| potion | 81.6 [80.3–82.8] | 0.829 | 98.2 [97.8–98.6] | 0.997 |
| blink | 81.2 [79.8–82.5] | 0.854 | 98.1 [97.6–98.5] | 0.996 |
| tfidf | 84.5 [83.3–85.7] | 0.877 | 98.0 [97.5–98.4] | 0.998 |
| e5 zero-shot | 71.9 [70.3–73.6] | 0.857 | 82.9 [81.7–84.2] | 0.857 |
| gemma zero-shot | 63.8 [62.0–65.5] | 0.626 | 69.3 [67.8–70.8] | 0.626 |
| blink zero-shot | 50.9 [49.4–52.5] | 0.376 | 53.1 [51.5–54.6] | 0.376 |
| potion zero-shot | 44.5 [43.1–45.7] | 0.315 | 48.7 [47.2–50.1] | 0.315 |

### Owner's 22 real messages (smoke check; trained on all synthetic, frozen)

| Contestant | Spam: correct of 22 (TP/FP/FN) | Bot: correct of 22 (FP) | Remember: correct of 15 (TP/FP/FN) | Remember F1 (positive class) |
|---|---|---|---|---|
| potion+meta (meta mostly missing) | 15 (2/7/0) | 22 (0) | 14 (7/1/0) | 0.93 |
| meta only (meta mostly missing) | 11 (2/11/0) | 22 (0) | 12 (7/3/0) | 0.82 |
| fasttext+meta stacked (meta mostly missing) | 13 (1/8/1) | 22 (0) | 12 (5/1/2) | 0.77 |
| gemma+meta (meta mostly missing) | 14 (2/8/0) | 22 (0) | 12 (5/1/2) | 0.77 |
| blink+meta (meta mostly missing) | 14 (2/8/0) | 22 (0) | 12 (6/2/1) | 0.8 |
| blink+meta stacked (meta mostly missing) | 15 (2/7/0) | 21 (1) | 12 (5/1/2) | 0.77 |
| tfidf+meta (meta mostly missing) | 13 (2/9/0) | 22 (0) | 11 (6/3/1) | 0.75 |
| tfidf+meta stacked (meta mostly missing) | 12 (2/10/0) | 22 (0) | 11 (4/1/3) | 0.67 |
| e5+meta (meta mostly missing) | 13 (2/9/0) | 22 (0) | 11 (6/3/1) | 0.75 |
| e5+meta stacked (meta mostly missing) | 19 (1/2/1) | 22 (0) | 11 (4/1/3) | 0.67 |
| potion+meta stacked (meta mostly missing) | 17 (2/5/0) | 22 (0) | 11 (4/1/3) | 0.67 |
| e5 zero-shot, margin>0 | 6 (2/16/0) | 13 (9) | 10 (4/2/3) | 0.62 |
| potion zero-shot | 18 (0/2/2) | 21 (1) | 10 (3/1/4) | 0.55 |
| potion zero-shot, margin>0 | 17 (2/5/0) | 18 (4) | 10 (4/2/3) | 0.62 |
| blink | 17 (1/4/1) | 17 (5) | 10 (3/1/4) | 0.55 |
| blink zero-shot, margin>0 | 14 (2/8/0) | 8 (14) | 10 (4/2/3) | 0.62 |
| tfidf | 16 (2/6/0) | 19 (3) | 9 (2/1/5) | 0.4 |
| fasttext | 20 (0/0/2) | 21 (1) | 9 (1/0/6) | 0.25 |
| e5 | 17 (2/5/0) | 17 (5) | 9 (2/1/5) | 0.4 |
| gemma | 18 (1/3/1) | 19 (3) | 9 (2/1/5) | 0.4 |
| gemma+meta stacked (meta mostly missing) | 18 (1/3/1) | 22 (0) | 9 (2/1/5) | 0.4 |
| blink zero-shot | 18 (1/3/1) | 13 (9) | 9 (3/2/4) | 0.5 |
| fasttext+meta (meta mostly missing) | 19 (1/2/1) | 22 (0) | 8 (1/1/6) | 0.22 |
| e5 zero-shot | 17 (0/3/2) | 21 (1) | 8 (1/1/6) | 0.22 |
| gemma zero-shot | 20 (2/2/0) | 16 (6) | 8 (1/1/6) | 0.22 |
| gemma zero-shot, margin>0 | 18 (2/4/0) | 14 (8) | 8 (2/2/5) | 0.36 |
| potion | 19 (1/2/1) | 18 (4) | 8 (0/0/7) | 0.0 |
| rules (mail score >= 3) (meta mostly missing) | 20 (0/0/2) | — | — | — |
| rules (is_bot flag) (meta mostly missing) | — | 22 (0) | — | — |

### Network check (no-network sandbox, strace, 5 runs each, synthetic data)

| Library run | Runs with attempts | DNS queries per attempting run | Unix sockets reached |
|---|---|---|---|
| e5_python_ort1.32 | 0 of 5 | — | 0 |
| gemma_python_ort1.32 | 5 of 5 | 24, 24, 24, 32, 32 | 0 |
| potion_model2vec | 0 of 5 | — | 0 |
| blink_model2vec | 0 of 5 | — | 0 |
| tfidf_fasttext | 0 of 5 | — | 0 |
| e5_wirecat_node_ort1.30 | 0 of 5 | — | 0 |
| e5_python_ort1.32_long | 3 of 3 | 32, 32, 32 | 0 |
| e5_wirecat_node_ort1.30_long | 3 of 3 | 40, 40, 40 | 0 |
| e5_python_ort1.32_long_ORT_DISABLE_TELEMETRY | 0 of 2 | — | 0 |
| e5_wirecat_node_ort1.30_long_ORT_DISABLE_TELEMETRY | 0 of 2 | — | 0 |
| gemma_python_ort1.32_ORT_DISABLE_TELEMETRY | 0 of 3 | — | 0 |
| potion_model2vec_long | 0 of 1 | — | 0 |
| blink_model2vec_long | 0 of 1 | — | 0 |
| tfidf_fasttext_long | 0 of 1 | — | 0 |
