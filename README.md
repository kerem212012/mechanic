# Механик

A Django storefront for heavy-equipment parts. The `/catalog/` page supports
category navigation, pagination, and search by SKU, OEM/alternate codes, brand,
name, or equipment fitment. The session-based `/cart/` supports adding,
changing, and removing priced items. Parts enquiries are stored and managed
in Django admin.

The catalog includes 255 CASE / New Holland parts from the supplied catalog.
Their OEM codes, alternate codes, weights, and fitment notes are imported by a
Django data migration. Since the source has no prices, these items are marked
as price-on-request and cannot be added to the cart. Each of the 255 catalog
entries is linked to the photo in its numbered PDF row. Items without a photo
use the existing category icon fallback.

The catalog also includes 167 multi-brand agricultural parts from the Hydro
pump E-catalogue workbook. OEM codes stored as Excel numbers are normalized;
entries already represented in the catalog and the row without a description
are skipped. The workbook has no values in its PICS columns, so these items use
the existing category icon fallback. They are also marked as price-on-request.

## Run locally (Windows PowerShell)

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

Open `http://127.0.0.1:8000/`. Use
`.\.venv\Scripts\python.exe manage.py createsuperuser` to create an
administrator for `/admin/`. Set real prices, stock status, and contact details
before launch.
