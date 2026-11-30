from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('pigments', '0006_manuscript_illumination'),
    ]

    operations = [
        migrations.RenameField(
            model_name='paint',
            old_name='hex_color',
            new_name='pigment_code',
        ),
        migrations.AlterField(
            model_name='paint',
            name='pigment_code',
            field=models.CharField(blank=True, help_text='Colour Index codes of the pigments the brand uses in this paint, e.g. "PW6, PB29". Saved sorted, so the order you type them in doesn\'t matter.', max_length=100),
        ),
    ]
