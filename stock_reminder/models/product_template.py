# In stock_reminder/models/product_template.py
from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    monitor_stock = fields.Boolean(
        string='Monitor Stock Level',
        help="Enable low stock notifications for this product."
    )
    min_stock_qty = fields.Float(
        string='Minimum Quantity',
        help="The minimum on hand quantity before a notification is sent."
    )

    @api.model
    def _get_low_stock_recipient_emails(self):
        emails = set()
        inventory_user_group = self.env.ref('stock.group_stock_user', raise_if_not_found=False)
        inventory_admin_group = self.env.ref('stock.group_stock_manager', raise_if_not_found=False)
        purchase_user_group = self.env.ref('purchase.group_purchase_user', raise_if_not_found=False)
        purchase_admin_group = self.env.ref('purchase.group_purchase_manager', raise_if_not_found=False)
        
        groups = [g for g in [inventory_user_group, inventory_admin_group, purchase_user_group, purchase_admin_group] if g]
        if not groups:
            return []

        for user in self.env['res.users'].search([('groups_id', 'in', [g.id for g in groups])]):
            if user.email:
                emails.add(user.email)
        return list(emails)

    @api.model
    def _get_low_stock_recipient_partners(self):
        partners = self.env['res.partner']
        inventory_user_group = self.env.ref('stock.group_stock_user', raise_if_not_found=False)
        inventory_admin_group = self.env.ref('stock.group_stock_manager', raise_if_not_found=False)
        purchase_user_group = self.env.ref('purchase.group_purchase_user', raise_if_not_found=False)
        purchase_admin_group = self.env.ref('purchase.group_purchase_manager', raise_if_not_found=False)
        
        groups = [g for g in [inventory_user_group, inventory_admin_group, purchase_user_group, purchase_admin_group] if g]
        if not groups:
            return partners

        for user in self.env['res.users'].search([('groups_id', 'in', [g.id for g in groups])]):
            partners |= user.partner_id
        return partners


    @api.model
    def _cron_check_low_stock(self):
        _logger.info("Running Daily Low Stock Check...")
        
        self_sudo = self.sudo()
        
        products_to_check = self_sudo.env['product.product'].search([
            ('monitor_stock', '=', True)
        ])
        
        low_stock_products = products_to_check.filtered(
            lambda p: p.qty_available < p.min_stock_qty
        )

        if not low_stock_products:
            _logger.info("No products are low on stock. No notifications will be sent.")
            return

        # --- NEW: Create the dynamic subject with the current date ---
        today_str = fields.Date.today().strftime('%d-%m-%Y')
        subject = f"Low Stock Report {today_str}"

        # --- 1. SEND SUMMARY EMAIL ---
        recipient_emails = self_sudo._get_low_stock_recipient_emails()
        if recipient_emails:
            template = self_sudo.env.ref('stock_reminder.email_template_low_stock_digest', raise_if_not_found=False)
            if template:
                ctx = {'low_stock_products': low_stock_products}
                email_values = template.with_context(ctx).generate_email(0, ['subject', 'body_html'])
                email_values['email_to'] = ','.join(recipient_emails)
                # --- UPDATE THE SUBJECT HERE ---
                email_values['subject'] = subject
                mail_record = self_sudo.env['mail.mail'].create(email_values)
                mail_record.send()

        # --- 2. SEND DIRECT INTERNAL MESSAGE ---
        recipient_partners = self_sudo._get_low_stock_recipient_partners()
        if recipient_partners:
            product_lines = []
            for i, p in enumerate(low_stock_products, 1):
                product_lines.append(
                    f"{i}. <b>Product:</b> {p.display_name}, "
                    f"<b>On Hand Quantity:</b> {p.qty_available}, "
                    f"<b>Minimum Quantity:</b> {p.min_stock_qty}"
                )
            
            message_body = (
                "Low Stock Alert:<br/>"
                "Quantity for the following products has fallen below the minimum threshold:<br/><br/>" +
                "<br/>".join(product_lines)
            )
            
            author_id = self_sudo.env.user.partner_id.id
            
            for partner in recipient_partners:
                if partner.id == author_id:
                    continue
                
                channel = self_sudo.env['mail.channel'].search([
                    ('channel_partner_ids', '=', partner.id),
                    ('channel_partner_ids', '=', author_id),
                    ('channel_type', '=', 'chat'),
                ], limit=1)
                
                if not channel:
                    channel = self_sudo.env['mail.channel'].create({
                        'channel_partner_ids': [(4, partner.id), (4, author_id)],
                        'channel_type': 'chat',
                        'name': f"{partner.name}, {self_sudo.env.user.name}",
                    })
            
                channel.message_post(
                    body=message_body,
                    # --- UPDATE THE SUBJECT HERE ---
                    subject=subject,
                    author_id=author_id,
                    message_type='comment',
                    subtype_xmlid='mail.mt_comment'
                )

            _logger.info(f"Low stock internal notification sent to {len(recipient_partners)} partners.")