from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    UserCreationForm,
)

from .models import (
    Category,
    Order,
    PageDescription,
    PageSection,
    PartsRequest,
    Product,
    SavedEquipment,
)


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


class PageDescriptionForm(forms.ModelForm):
    class Meta:
        model = PageDescription
        fields = ("description",)
        labels = {"description": "Описание страницы"}
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }


class PageSectionForm(forms.ModelForm):
    class Meta:
        model = PageSection
        fields = ("title", "text")
        labels = {
            "title": "Заголовок блока",
            "text": "Текст блока",
        }
        widgets = {
            "text": forms.Textarea(attrs={"rows": 4}),
        }


class ProductManagementForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = (
            "category",
            "name",
            "sku",
            "brand",
            "oem_code",
            "alternate_codes",
            "weight_kg",
            "fitment",
            "photo",
            "price",
            "price_is_estimate",
            "in_stock",
            "quote_only",
        )


class CategoryManagementForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "slug", "description", "icon", "parent")

    def clean_parent(self):
        parent = self.cleaned_data["parent"]
        if not parent or not self.instance.pk:
            return parent

        ancestor = parent
        while ancestor:
            if ancestor.pk == self.instance.pk:
                raise forms.ValidationError(
                    "Нельзя сделать категорию родителем самой себе или её предку."
                )
            ancestor = ancestor.parent
        return parent


class OrderManagementForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = (
            "customer_name",
            "phone",
            "city",
            "address",
            "comment",
            "status",
        )
        labels = {
            "customer_name": "Имя покупателя",
            "phone": "Телефон",
            "city": "Город",
            "address": "Адрес",
            "comment": "Комментарий",
            "status": "Статус",
        }

    def clean_phone(self):
        return validate_phone_number(self.cleaned_data["phone"])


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
