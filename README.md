# contact_segment

Odoo 19 module that adds customer segment selection and additional contact fields to `res.partner`.

## Features

- **Contact Type** — Radio toggle between Company and Individual, driving conditional field visibility
- **Business Type** — Corporate, Hotel, Spa or Salon, Supplier (shown for companies)
- **Customer Type** — Retail, Employee (shown for individuals)
- **First Name / Surname** — Split name fields for individual contacts, auto-composing the `name` field
- **Birthday** — Day and month fields for individual contacts
- **Sales Person / Sub Sales Person** — Primary and secondary salesperson assignment
- **Lead Source** — Free-text field for tracking lead origin
- **Source (Marketplace)** — Ecwid, Shopify, or WhatsApp origin selector
- **Industry** — Auto-set to Hospitality for hotel contacts

## Required Fields

The module enforces required fields via constraint based on contact type:

| Field | Company | Individual |
|-------|---------|------------|
| Company / First+Last Name | Yes | Yes |
| Mobile | Yes | Yes |
| Email | Yes | Yes |
| City | Yes | Yes |
| Country | Yes | Yes |
| Sales Person | Yes | Yes |
| Parent Company | Hotel, Spa/Salon | - |
| Birthday Day/Month | - | Yes |

## Compatibility

- **Odoo** 19.0
- **License** LGPL-3
- **Dependency** `base` only

## Installation

Copy or clone this module into your Odoo addons path, then install via **Apps > Update Apps List** and search for "contact_segment".
