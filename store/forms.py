from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    UserCreationForm,
)

from .models import PartsRequest, SavedEquipment


def validate_phone_number(phone):
    digits = "".join(character for character in phone if character.isdigit())
    if len(digits) < 10:
        raise forms.ValidationError("Укажите номер телефона целиком.")
    return phone


class StoreAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label="Имя пользователя",
        widget=forms.TextInput(
            attrs={"autocomplete": "username", "autofocus": True}
        ),
    )
    password = forms.CharField(
        label="Пароль",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )


class StoreUserCreationForm(UserCreationForm):
    email = forms.EmailField(label="Электронная почта")

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "email", "first_name", "last_name")
        widgets = {
            "username": forms.TextInput(attrs={"autocomplete": "username"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
        }

    field_order = (
        "username",
        "email",
        "first_name",
        "last_name",
        "password1",
        "password2",
    )


class StoreProfileForm(forms.ModelForm):
    email = forms.EmailField(label="Электронная почта")

    class Meta:
        model = get_user_model()
        fields = ("username", "email", "first_name", "last_name")
        widgets = {
            "username": forms.TextInput(attrs={"autocomplete": "username"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
        }


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(
        label="Имя покупателя",
        max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "name"}),
    )
    phone = forms.CharField(
        label="Телефон",
        max_length=30,
        widget=forms.TextInput(
            attrs={"autocomplete": "tel", "inputmode": "tel"}
        ),
    )
    city = forms.CharField(
        label="Город",
        max_length=120,
        widget=forms.TextInput(attrs={"autocomplete": "address-level2"}),
    )
    address = forms.CharField(
        label="Адрес доставки",
        max_length=255,
        widget=forms.TextInput(attrs={"autocomplete": "street-address"}),
    )
    comment = forms.CharField(
        label="Комментарий к заказу",
        max_length=1000,
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    def clean_phone(self):
        return validate_phone_number(self.cleaned_data["phone"])


class SavedEquipmentForm(forms.ModelForm):
    class Meta:
        model = SavedEquipment
        fields = ("manufacturer", "model_name", "year", "notes")
        labels = {
            "manufacturer": "Производитель",
            "model_name": "Модель",
            "year": "Год выпуска",
            "notes": "Примечание",
        }
        widgets = {
            "manufacturer": forms.TextInput(attrs={"autocomplete": "organization"}),
            "model_name": forms.TextInput(),
            "year": forms.NumberInput(attrs={"min": "1900", "max": "2100"}),
            "notes": forms.TextInput(),
        }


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
        return validate_phone_number(self.cleaned_data["phone"])
