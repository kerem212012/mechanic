from django import forms

from .models import PartsRequest


class PartsRequestForm(forms.ModelForm):
    class Meta:
        model = PartsRequest
        fields = ["phone", "details"]
        widgets = {
            "phone": forms.TextInput(
                attrs={
                    "placeholder": "+7 (___) ___-__-__",
                    "autocomplete": "tel",
                    "inputmode": "tel",
                }
            ),
            "details": forms.Textarea(
                attrs={
                    "placeholder": "Марка техники, артикул или описание детали",
                    "rows": 3,
                }
            ),
        }

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        digits = "".join(character for character in phone if character.isdigit())
        if len(digits) < 10:
            raise forms.ValidationError("Укажите номер телефона целиком.")
        return phone
