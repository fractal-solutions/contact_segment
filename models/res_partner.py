# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def _register_hook(self):
        res = super()._register_hook()
        self._ensure_contact_segment_columns()
        return res

    def _ensure_contact_segment_columns(self):
        """Keep DB usable if restored fields deploy before module upgrade."""
        columns = {
            'x_contact_segment': 'varchar',
            'x_contact_kind': 'varchar',
            'x_company_type': 'varchar',
            'x_individual_type': 'varchar',
            'x_marketplace': 'varchar',
            'x_first_name': 'varchar',
            'x_last_name': 'varchar',
            'x_sub_salesperson_id': 'integer',
            'x_lead_source': 'varchar',
            'x_birthday_day': 'integer',
            'x_birthday_month': 'integer',
        }
        for column_name, column_type in columns.items():
            self.env.cr.execute(
                'ALTER TABLE res_partner ADD COLUMN IF NOT EXISTS "%s" %s'
                % (column_name, column_type)
            )

    x_contact_segment = fields.Selection(
        selection=[
            ('retail', 'Retail'),
            ('corporate', 'Corporate'),
            ('hotel', 'Hotel'),
            ('spa_salon', 'Spa or Salon'),
            ('supplier', 'Supplier'),
            ('employee', 'Employee'),
            ('ecwid', 'Ecwid'),
        ],
        string='Legacy Contact Type',
        tracking=True,
        index=True,
    )

    x_contact_kind = fields.Selection(
        selection=[
            ('company', 'Company'),
            ('individual', 'Individual'),
        ],
        string='Contact Type',
        default=lambda self: self._default_contact_kind(),
        tracking=True,
        index=True,
    )

    x_company_type = fields.Selection(
        selection=[
            ('corporate', 'Corporate'),
            ('hotel', 'Hotel'),
            ('spa_salon', 'Spa or Salon'),
            ('supplier', 'Supplier'),
        ],
        string='Business Type',
    )

    x_individual_type = fields.Selection(
        selection=[
            ('retail', 'Retail'),
            ('employee', 'Employee'),
        ],
        string='Customer Type',
    )

    x_marketplace = fields.Selection(
        selection=[
            ('ecwid', 'Ecwid'),
            ('shopify', 'Shopify'),
            ('whatsapp', 'WhatsApp'),
        ],
        string='Source',
    )

    x_first_name = fields.Char(string='First Name')
    x_last_name = fields.Char(string='Surname')
    x_sub_salesperson_id = fields.Many2one(
        'res.users',
        string='Sub Sales Person',
        domain="[('share', '=', False)]",
        help='Optional secondary salesperson for follow-up and reporting.',
    )
    x_lead_source = fields.Char(string='Lead Source')
    x_birthday_day = fields.Integer(string='Birthday Day')
    x_birthday_month = fields.Integer(string='Birthday Month')

    def _default_contact_kind(self):
        return 'company' if self.env.context.get('default_is_company') else 'individual'

    def _default_company_type(self):
        return 'corporate'

    def _default_individual_type(self):
        return 'retail'

    def _get_effective_kind(self):
        self.ensure_one()
        if self.x_contact_kind:
            return self.x_contact_kind
        return 'company' if self.is_company else 'individual'

    def _get_effective_subtype(self):
        self.ensure_one()
        if self._get_effective_kind() == 'company':
            return self.x_company_type or self._default_company_type()
        return self.x_individual_type or self._default_individual_type()

    def _get_hospitality_industry(self):
        industry = self.env['res.partner.industry'].sudo().search([('name', '=', 'Hospitality')], limit=1)
        if not industry:
            industry = self.env['res.partner.industry'].sudo().create({'name': 'Hospitality'})
        return industry

    def _compute_display_name_from_parts(self):
        self.ensure_one()
        parts = [self.x_first_name or '', self.x_last_name or '']
        return ' '.join(part for part in parts if part).strip()

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        kind = values.get('x_contact_kind') or self._default_contact_kind()
        values['x_contact_kind'] = kind
        values['is_company'] = kind == 'company'
        if kind == 'company':
            values['x_company_type'] = values.get('x_company_type') or self._default_company_type()
            values['x_individual_type'] = False
            values['employee'] = False
            if values.get('x_company_type') == 'hotel':
                values['industry_id'] = self._get_hospitality_industry().id
        else:
            values['x_individual_type'] = values.get('x_individual_type') or self._default_individual_type()
            values['x_company_type'] = False
            values['employee'] = values['x_individual_type'] == 'employee'
        return values

    @api.onchange('x_contact_kind')
    def _onchange_contact_kind(self):
        for partner in self:
            if partner.x_contact_kind == 'company':
                partner.is_company = True
                partner.employee = False
                partner.x_company_type = partner.x_company_type or partner._default_company_type()
                partner.x_individual_type = False
            elif partner.x_contact_kind == 'individual':
                partner.is_company = False
                partner.x_individual_type = partner.x_individual_type or partner._default_individual_type()
                partner.employee = partner.x_individual_type == 'employee'
                partner.x_company_type = False

    @api.onchange('x_company_type')
    def _onchange_company_type(self):
        for partner in self:
            if partner.x_company_type:
                partner.x_contact_kind = 'company'
                partner.is_company = True
                partner.employee = False
                partner.x_individual_type = False
                if partner.x_company_type == 'hotel':
                    partner.industry_id = partner._get_hospitality_industry()

    @api.onchange('x_individual_type')
    def _onchange_individual_type(self):
        for partner in self:
            if partner.x_individual_type:
                partner.x_contact_kind = 'individual'
                partner.is_company = False
                partner.employee = partner.x_individual_type == 'employee'
                partner.x_company_type = False
                if partner.x_individual_type in {'retail', 'employee'}:
                    display_name = partner._compute_display_name_from_parts()
                    if display_name:
                        partner.name = display_name

    @api.onchange('x_first_name', 'x_last_name')
    def _onchange_contact_name_parts(self):
        for partner in self:
            if partner._get_effective_kind() == 'individual' and partner._get_effective_subtype() in {'retail', 'employee'}:
                display_name = partner._compute_display_name_from_parts()
                if display_name:
                    partner.name = display_name

    @api.constrains('x_contact_kind', 'x_company_type', 'x_individual_type', 'x_first_name', 'x_last_name', 'mobile', 'email', 'city', 'country_id', 'user_id', 'parent_id', 'x_birthday_day', 'x_birthday_month')
    def _check_contact_segment_requirements(self):
        if self.env.context.get('install_mode') or self.env.context.get('skip_contact_segment_validation'):
            return

        subtype_labels = dict(self._fields['x_company_type'].selection + self._fields['x_individual_type'].selection)
        for partner in self:
            kind = partner._get_effective_kind()
            subtype = partner._get_effective_subtype()
            missing = []

            def add_missing(field_name, label):
                if not partner[field_name]:
                    missing.append(label)

            add_missing('user_id', 'Sales Person')

            if kind == 'company':
                add_missing('name', 'Company Name')
                add_missing('mobile', 'Mobile')
                add_missing('email', 'Email')
                add_missing('city', 'City')
                add_missing('country_id', 'Country')

                if subtype in {'hotel', 'spa_salon'}:
                    add_missing('parent_id', 'Parent Company')
            else:
                add_missing('x_first_name', 'First Name')
                add_missing('x_last_name', 'Surname')
                add_missing('mobile', 'Mobile')
                add_missing('email', 'Email')
                add_missing('city', 'City')
                add_missing('country_id', 'Country')
                add_missing('x_birthday_day', 'Birthday Day')
                add_missing('x_birthday_month', 'Birthday Month')

            if partner.x_birthday_day and not 1 <= partner.x_birthday_day <= 31:
                raise ValidationError(_('Birthday Day must be between 1 and 31.'))
            if partner.x_birthday_month and not 1 <= partner.x_birthday_month <= 12:
                raise ValidationError(_('Birthday Month must be between 1 and 12.'))

            if missing:
                raise ValidationError(_(
                    'Please fill in the required fields for %(segment)s: %(fields)s'
                ) % {
                    'segment': subtype_labels.get(subtype, 'Contact'),
                    'fields': ', '.join(missing),
                })
