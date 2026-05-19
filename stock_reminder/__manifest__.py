# stock_reminder/__manifest__.py
{
    'name': 'Stock Reminder Notifications',
    'version': '1.0',
    'summary': 'Send email notifications for low stock levels.',
    'author': 'DPS-2025',
    'category': 'Inventory/Inventory',
    'depends': ['stock', 'purchase'],
    'data': [
        'data/ir_cron_data.xml',
        'data/mail_template_low_stock.xml',
        'views/product_views.xml',
        'views/product_category_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}