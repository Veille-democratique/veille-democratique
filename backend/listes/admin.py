from django.contrib import admin

from listes.models import Classement, Expression, ImportListes, Occurrence, Seance, VolumeMensuel

admin.site.register([Expression, Seance, Occurrence, Classement, VolumeMensuel, ImportListes])
