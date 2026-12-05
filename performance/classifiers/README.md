# Classifiers

Labelling messages with small local models instead of a generative LLM.

- [message-labels](message-labels/README.md): spam/promo, bot and "worth remembering" on 601 synthetic messages
  (71% Russian), content type in large groups, transfer to the public alt-gnome Telegram spam set, and a 22-message
  smoke check on the owner's data. EmbeddingGemma + logistic regression leads on spam (87.6 macro-F1, 97.5 on
  alt-gnome) and content type (89.0) at about 15 messages/s; bot is decided by metadata; "worth remembering" is
  not decided. Also: direct onnxruntime runs try to send telemetry unless `ORT_DISABLE_TELEMETRY=1` is set; shipped
  WireCat sets it (2026-12-01).
