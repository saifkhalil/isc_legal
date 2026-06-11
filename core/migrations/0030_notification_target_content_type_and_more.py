from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('contenttypes', '0002_remove_content_type_name'),
        ('core', '0029_savedview_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='notification',
            name='target_content_type',
            field=models.ForeignKey(
                blank=True, editable=False, null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='notification_target',
                to='contenttypes.contenttype',
            ),
        ),
        migrations.AddField(
            model_name='notification',
            name='target_object_id',
            field=models.PositiveIntegerField(blank=True, editable=False, null=True),
        ),
    ]
