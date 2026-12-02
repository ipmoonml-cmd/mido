from . import fonts
from .aiohttp_helper import AioHttp
from .utils import *

# Load helpers in dependency order. `chatbot` is imported LAST and guarded:
# it does `from zira import zedub` + `from zira.helpers.functions import ...`,
# a circular import while zira/__init__ is still initialising. Importing it
# first used to raise ImportError (e.name='zira'), which the old loop turned
# into `pip install zira` x6 and left helpers half-loaded, breaking 17 plugins.
flag = True
check = 0
while flag:
    try:
        from .functions import *
        try:
            from .memeifyhelpers import *
        except Exception:
            # ImageMagick / wand not installed here, so memeifyhelpers cannot
            # import. Define stubs so plugins that import its names can still
            # load; only the commands that actually call them will fail,
            # with a clear message instead of a load failure.
            def asciiart(*args, **kwargs):
                raise RuntimeError("ImageMagick (wand) غير مثبّت — أمر الصورة ده مش هيشتغل هنا")

            def get_warp_length(width):
                raise RuntimeError("ImageMagick (wand) غير مثبّت")

            async def zed_meme(*args, **kwargs):
                raise RuntimeError("ImageMagick (wand) غير مثبّت — أمر الميم ده مش هيشتغل هنا")

            async def zed_meeme(*args, **kwargs):
                raise RuntimeError("ImageMagick (wand) غير مثبّت — أمر الميم ده مش هيشتغل هنا")

            async def silently_send_message(*args, **kwargs):
                raise RuntimeError("ImageMagick (wand) غير مثبّت")

            async def thumb_from_audio(*args, **kwargs):
                raise RuntimeError("ImageMagick (wand) غير مثبّت — أمر الصورة ده مش هيشتغل هنا")
        from .progress import *
        from .qhelper import process
        from .tools import *
        from .utils import _zedtools, _zedutils, _format

        break
    except ModuleNotFoundError as e:
        # Only pip-install a real missing third-party package, never
        # 'zira' / 'zira.helpers' (those are circular-import ImportErrors,
        # not missing pip packages).
        if e.name and not e.name.startswith("zira"):
            install_pip(e.name)
        check += 1
        if check > 5:
            break

# chatbot last, best-effort only — a failure here must not break helpers.
try:
    from .chatbot import *
except Exception:
    pass
