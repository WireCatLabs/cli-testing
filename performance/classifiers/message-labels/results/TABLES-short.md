**Spam / promo**

| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s | Size | Network |
|---|---|---|---|---|---|
| gemma+meta stacked +chat prior | 92.8 [89.6–95.6] | 0.938 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| gemma+meta stacked | 92.3 [88.7–95.5] | 0.97 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| gemma | 87.6 [83.6–91.2] | 0.918 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| fasttext+meta | 81.2 [76.0–86.0] | 0.848 | 52,785 | 401 MB | silent (0 of 6 runs) |
| e5+meta stacked | 80.1 [75.6–84.8] | 0.824 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| tfidf | 78.9 [74.0–83.4] | 0.744 | 9,821 | 1 MB | silent (0 of 6 runs) |
| e5 | 78.2 [74.0–82.3] | 0.772 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| potion+meta stacked | 77.9 [73.2–82.2] | 0.764 | 120,875 | 531 MB | silent (0 of 6 runs) |
| fasttext | 77.6 [72.0–82.9] | 0.764 | 52,785 | 401 MB | silent (0 of 6 runs) |
| tfidf+meta stacked | 77.3 [71.9–82.5] | 0.741 | 9,821 | 1 MB | silent (0 of 6 runs) |
| potion | 76.5 [72.5–80.1] | 0.681 | 120,875 | 531 MB | silent (0 of 6 runs) |
| blink+meta stacked | 76.0 [70.7–80.8] | 0.782 | 473,271 | 268 MB | silent (0 of 6 runs) |
| blink | 74.5 [69.7–79.0] | 0.667 | 473,271 | 268 MB | silent (0 of 6 runs) |
| gemma zero-shot | 71.9 [66.6–76.7] | 0.6 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| e5 zero-shot | 69.1 [64.1–74.0] | 0.506 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| meta only | 65.2 [59.1–70.9] | 0.53 | — | — | n/a |
| rules (mail score >= 3) | 58.0 [48.5–66.7] | 0.31 | — | — | n/a |

**Automated / bot**

| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s | Size | Network |
|---|---|---|---|---|---|
| meta only | 96.9 [93.4–99.3] | 0.962 | — | — | n/a |
| tfidf+meta stacked | 96.9 [93.7–99.3] | 0.962 | 9,821 | 1 MB | silent (0 of 6 runs) |
| e5+meta stacked | 96.9 [93.3–99.3] | 0.964 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| potion+meta stacked | 96.9 [93.2–99.3] | 0.963 | 120,875 | 531 MB | silent (0 of 6 runs) |
| gemma+meta stacked +chat prior | 96.6 [93.1–99.2] | 0.96 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| gemma+meta stacked | 96.4 [92.8–99.1] | 0.969 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| blink+meta stacked | 96.4 [92.8–99.0] | 0.963 | 473,271 | 268 MB | silent (0 of 6 runs) |
| fasttext+meta | 92.4 [87.2–96.3] | 0.961 | 52,785 | 401 MB | silent (0 of 6 runs) |
| gemma | 81.4 [74.7–86.5] | 0.76 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| rules (is_bot flag) | 76.7 [65.7–85.2] | 0.545 | — | — | n/a |
| tfidf | 73.7 [66.2–80.1] | 0.577 | 9,821 | 1 MB | silent (0 of 6 runs) |
| e5 | 72.6 [66.0–78.3] | 0.702 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| potion | 72.3 [65.8–77.8] | 0.597 | 120,875 | 531 MB | silent (0 of 6 runs) |
| blink | 71.8 [65.6–77.3] | 0.569 | 473,271 | 268 MB | silent (0 of 6 runs) |
| fasttext | 70.0 [63.5–76.4] | 0.604 | 52,785 | 401 MB | silent (0 of 6 runs) |
| gemma zero-shot | 62.7 [56.1–69.0] | 0.389 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| e5 zero-shot | 57.0 [51.9–61.8] | 0.264 | 192 | 135 MB | **attempts** in 3 of 8 runs |

**Worth remembering (1-1, small groups, mail, service DMs)**

| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s | Size | Network |
|---|---|---|---|---|---|
| gemma | 87.6 [84.2–90.8] | 0.899 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| gemma+meta stacked | 87.3 [83.9–90.0] | 0.907 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| fasttext+meta | 85.9 [81.5–89.8] | 0.879 | 52,785 | 401 MB | silent (0 of 6 runs) |
| fasttext | 85.5 [81.8–88.9] | 0.853 | 52,785 | 401 MB | silent (0 of 6 runs) |
| gemma+meta stacked +chat prior | 84.8 [81.4–88.1] | 0.784 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| potion+meta stacked | 84.6 [80.7–88.2] | 0.857 | 120,875 | 531 MB | silent (0 of 6 runs) |
| tfidf | 82.6 [78.3–86.3] | 0.842 | 9,821 | 1 MB | silent (0 of 6 runs) |
| e5+meta stacked | 82.2 [77.6–86.1] | 0.852 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| potion | 82.1 [77.7–86.2] | 0.838 | 120,875 | 531 MB | silent (0 of 6 runs) |
| blink+meta stacked | 81.9 [78.0–85.2] | 0.822 | 473,271 | 268 MB | silent (0 of 6 runs) |
| e5 | 80.7 [76.4–84.7] | 0.854 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| tfidf+meta stacked | 80.1 [75.7–83.9] | 0.82 | 9,821 | 1 MB | silent (0 of 6 runs) |
| blink | 78.7 [74.6–82.8] | 0.757 | 473,271 | 268 MB | silent (0 of 6 runs) |
| gemma zero-shot | 76.7 [72.2–80.9] | 0.727 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| meta only | 74.5 [70.3–78.5] | 0.655 | — | — | n/a |
| e5 zero-shot | 67.8 [61.7–72.9] | 0.577 | 192 | 135 MB | **attempts** in 3 of 8 runs |

**Content type in large groups and channels (5 classes)**

| Contestant | Macro-F1 [95% CI] | PR-AUC | msgs/s | Size | Network |
|---|---|---|---|---|---|
| gemma+meta stacked | 90.0 [85.9–94.1] | 0.955 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| gemma | 89.0 [85.1–92.6] | 0.946 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| gemma+meta stacked +chat prior | 86.9 [81.8–91.7] | 0.912 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| e5 | 81.7 [75.7–86.4] | 0.86 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| e5+meta stacked | 78.1 [72.0–83.7] | 0.849 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| blink+meta stacked | 75.7 [70.8–79.9] | 0.81 | 473,271 | 268 MB | silent (0 of 6 runs) |
| potion+meta stacked | 72.6 [66.1–78.5] | 0.789 | 120,875 | 531 MB | silent (0 of 6 runs) |
| blink | 69.3 [62.8–75.9] | 0.753 | 473,271 | 268 MB | silent (0 of 6 runs) |
| tfidf | 68.7 [61.9–74.7] | 0.746 | 9,821 | 1 MB | silent (0 of 6 runs) |
| tfidf+meta stacked | 67.1 [59.5–73.4] | 0.729 | 9,821 | 1 MB | silent (0 of 6 runs) |
| potion | 66.8 [59.0–73.5] | 0.733 | 120,875 | 531 MB | silent (0 of 6 runs) |
| gemma zero-shot | 63.0 [56.0–69.2] | 0.77 | 15 | 218 MB | **attempts** in 5 of 5 runs |
| fasttext | 54.4 [48.7–59.2] | 0.626 | 52,785 | 401 MB | silent (0 of 6 runs) |
| meta only | 49.7 [42.7–55.0] | 0.526 | — | — | n/a |
| e5 zero-shot | 45.6 [40.3–50.9] | 0.602 | 192 | 135 MB | **attempts** in 3 of 8 runs |
| fasttext+meta | 43.0 [36.8–48.5] | 0.583 | 52,785 | 401 MB | silent (0 of 6 runs) |

