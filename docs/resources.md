# Resources · CaLLMe Champ
Shared by Uluhan (28 Nov 2026): "It's mainly focused on small language models, computer vision and resource-efficient AI applications."

| What | Link | What it's for us |
|---|---|---|
| Local LLMs (LM Studio) | https://lmstudio.ai/docs/app/basics | Desktop app: download and chat with small models offline. Easy for testing which small model answers best |
| Local models → Python (LM Studio server) | https://lmstudio.ai/docs/developer/core/server | Runs the model as a local server on the laptop, so our Python app calls it like an API, with no internet |
| Small vision-language models (SmolVLM) | https://huggingface.co/blog/smolervlm | Tiny models that look at an image and talk about it. Option: describe the scene directly, but slower than a detector + SLM |
| Computer vision (Ultralytics YOLO) | https://docs.ultralytics.com/usage/python | Fast detection and pose in a few lines. **Licence: AGPL-3.0** (fine for our public repo; know it before any commercial use). Good fallback |
| **Focoos AI** (event collaborator) | https://focoosai.github.io/focoos/ | **Our first choice for vision:** the sponsor's own library, MIT licence, runs on CPU (`focoos[onnx-cpu]`), has detection, segmentation, pose and classification models. Repo: https://github.com/FocoosAI/focoos |

## How they can fit together (general pattern, not an idea)
camera → **Focoos** model (or YOLO as fallback) sees something → simple code turns it into an event → **LM Studio** local server → small LLM explains it in words → app shows or says it. All offline.

## To test before Saturday (if pre-event prep is allowed)
1. LM Studio installed on all 3 laptops, with 2–3 small models downloaded (e.g. Qwen3 1.7B/4B, Gemma 3 4B, Llama 3.2 3B) and the server answering from Python.
2. A Focoos model (`focoos[onnx-cpu]`) running on the webcam, with speed **measured** on each laptop.
3. Same test with Ultralytics as a fallback, then compare speeds.
4. Optional: SmolVLM on a photo, to see whether it's fast enough to be worth it.
