from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivateCorrespondenceStorage(FileSystemStorage):

    def __init__(self):
        super().__init__()

    @property
    def location(self):
        return str(settings.PRIVATE_MEDIA_ROOT)