"""Shared paths for studio episodes. Run `bash studio/setup.sh` once per machine first."""
import os
STUDIO = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(STUDIO)
CACHE = os.path.join(STUDIO, ".cache")          # downloaded data (git-ignored)
FONTS = os.path.join(CACHE, "fonts") + "/"
NE = os.path.join(CACHE, "naturalearth") + "/"
KOKORO_MODEL = os.path.join(CACHE, "kokoro", "kokoro-v1.0.onnx")
KOKORO_VOICES = os.path.join(CACHE, "kokoro", "voices-v1.0.bin")
LOGOS = os.path.join(REPO, "assets") + "/"


def nasa_image(name):
    """NASA Blue Marble / shaded relief (public domain) shipped in the basemap-data pip package."""
    import mpl_toolkits.basemap_data as d
    for p in list(getattr(d, "__path__", [])) + [os.path.dirname(d.__file__ or "")]:
        f = os.path.join(p, name)
        if os.path.exists(f):
            return f
    raise FileNotFoundError(name + " not found — run studio/setup.sh")
