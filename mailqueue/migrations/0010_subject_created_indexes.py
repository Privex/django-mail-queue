import mailqueue.fields
from django.db import migrations, models

FIELDS = {
    'created': models.DateTimeField(auto_now_add=True, db_index=True, null=True,
                                    verbose_name='Created'),
    'subject': mailqueue.fields.IndexedCharField(blank=True, db_index=True, max_length=250,
                                                 verbose_name='Subject'),
}


def add_indexes(apps, schema_editor):
    model = apps.get_model('mailqueue', 'MailerMessage')
    if schema_editor.connection.vendor != 'mysql':
        for name, field in FIELDS.items():
            new_field = field.clone()
            new_field.set_attributes_from_name(name)
            new_field.model = model
            schema_editor.alter_field(model, model._meta.get_field(name), new_field)
        return
    # One ALTER for both indexes: each statement reads the whole table, which is minutes on
    # a large one (and blocks writes cluster-wide on Galera).
    qn = schema_editor.quote_name
    table = model._meta.db_table
    adds = ['ADD INDEX {} ({})'.format(
        qn(schema_editor._create_index_name(table, [name], suffix='')), qn(name))
        for name in FIELDS]
    schema_editor.execute('ALTER TABLE {} {}'.format(qn(table), ', '.join(adds)))


def drop_indexes(apps, schema_editor):
    model = apps.get_model('mailqueue', 'MailerMessage')
    for name in FIELDS:
        for index in schema_editor._constraint_names(model, [name], index=True):
            schema_editor.execute(schema_editor._delete_index_sql(model, index))


class Migration(migrations.Migration):

    dependencies = [
        ('mailqueue', '0009_to_address_varchar'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AlterField(model_name='mailermessage', name=name, field=field)
                for name, field in FIELDS.items()
            ],
            database_operations=[migrations.RunPython(add_indexes, drop_indexes)],
        ),
    ]
