"""Optional Cloudinary Django file storage backend."""

import os

import cloudinary.uploader
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible


@deconstructible
class CloudinaryMediaStorage(Storage):
    """Uploads media files to Cloudinary when USE_CLOUDINARY=True."""

    def _save(self, name, content):
        public_id = os.path.splitext(name)[0].replace("\\", "/")
        result = cloudinary.uploader.upload(
            content,
            public_id=f"campusfind/{public_id}",
            resource_type="image",
            overwrite=True,
        )
        return result["public_id"]

    def exists(self, name):
        return False

    def url(self, name):
        url, _ = cloudinary.utils.cloudinary_url(name, secure=True)
        return url

    def delete(self, name):
        try:
            cloudinary.uploader.destroy(name, resource_type="image")
        except Exception:
            pass
