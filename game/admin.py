from django.contrib import admin
from .models import DailyGame, Question, Answer

admin.site.register(DailyGame)
admin.site.register(Question)
admin.site.register(Answer)