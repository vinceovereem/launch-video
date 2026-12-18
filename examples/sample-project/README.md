# Acme Desk sample

A fictional desk tool used to exercise the engine. Nothing here is a real product, and the pictures are not photographs.

`footage_policy` is `synthetic-test` so pytest can render without stock footage. A real launch project stays on `real-only` and uses real photos, real clips, and real product UI. This fixture does not demonstrate AI-generated images; it uses an ffmpeg colour plate, a drawn logo, and a sine-plus-click tone.

```bash
pip install -e ".[dev]"
python examples/sample-project/generate_demo.py
launch-video build examples/sample-project --snap-to-beats
```

Exports land in `examples/sample-project/final-video/`.
The timeline is a few seconds long so the test stays small. A launch film is 60–90 seconds; the shot list and the guides show that shape.
