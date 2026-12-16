
import django.db.models.deletion
from django.db import migrations, models


def populate_position_departments(apps, schema_editor):
    Position = apps.get_model('organization', 'Position')
    OrgUnit = apps.get_model('organization', 'OrgUnit')

    db_alias = schema_editor.connection.alias

    positions = Position.objects.using(db_alias).all()

    for position in positions.iterator():

        if not position.org_unit_id:
            raise RuntimeError(
                f'Position {position.pk} has no organisational unit. '
                'Cannot determine its department.'
            )

        department_id = OrgUnit.objects.using(db_alias).values_list(
            'department_id',
            flat=True
        ).get(pk=position.org_unit_id)

        Position.objects.using(db_alias).filter(
            pk=position.pk
        ).update(department_id=department_id)


class Migration(migrations.Migration):

    dependencies = [
        ('organization', '0002_alter_department_options'),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name='position',
            name='unique_position_code_per_unit',
        ),

        migrations.AddField(
            model_name='position',
            name='department',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='positions',
                to='organization.department',
            ),
        ),

        migrations.RunPython(
            populate_position_departments,
            migrations.RunPython.noop,
        ),

        migrations.AlterField(
            model_name='position',
            name='org_unit',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='positions',
                to='organization.orgunit',
            ),
        ),

        migrations.AddConstraint(
            model_name='position',
            constraint=models.UniqueConstraint(
                fields=('department', 'code'),
                name='unique_position_code_per_department',
            ),
        ),
    ]
