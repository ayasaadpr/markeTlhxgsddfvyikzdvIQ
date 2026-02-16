from django.db import models

class ChatTrace(models.Model):
    session_id = models.CharField(max_length=128, default="default")
    input_text = models.TextField()
    llm_json = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
