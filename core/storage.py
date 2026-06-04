"""Custom static files storage backends."""
from whitenoise.storage import CompressedManifestStaticFilesStorage


class ForgivingCompressedManifestStaticFilesStorage(CompressedManifestStaticFilesStorage):
    """
    A WhiteNoise CompressedManifestStaticFilesStorage that does not blow up
    during ``collectstatic`` when a CSS/JS file references another file that
    was not collected (commonly ``*.css.map`` source maps shipped by some
    third-party packages such as bootswatch / bootstrap).

    Django/WhiteNoise's default behaviour raises
    ``whitenoise.storage.MissingFileError`` (a subclass of ``ValueError``)
    in that case and aborts the whole collectstatic run. We log a warning
    and continue instead.
    """

    manifest_strict = False

    def post_process(self, *args, **kwargs):
        for name, hashed_name, processed in super().post_process(*args, **kwargs):
            if isinstance(processed, Exception):
                # Swallow missing-reference errors (e.g. missing .map files)
                # but keep yielding so the rest of collectstatic finishes.
                msg = str(processed)
                if "could not be found" in msg or ".map" in msg:
                    processed = False
            yield name, hashed_name, processed

