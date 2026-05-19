# -*- coding: utf-8 -*-
from odoo import models, fields

class ProductCategory(models.Model):
    _inherit = 'product.category'

    # Add the 'active' field
    active = fields.Boolean(
        'Active', 
        default=True,
        help="If unchecked, it will allow you to hide the product category without removing it.")