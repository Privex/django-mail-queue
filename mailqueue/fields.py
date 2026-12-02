from django.db import models
from django.db.models.expressions import Col
from django.db.models.lookups import IContains

# Past this many matching ids (about 5 MB of SQL) use the plain LIKE instead. 170k ids
# took 1.5 s on pay.privex.io, so the IN list wins well before this.
MAX_PREFETCHED_IDS = 500000


class IndexedCharField(models.CharField):
    """
    A CharField whose ``icontains`` lookup can use the column's index on MySQL/MariaDB.

    ``LIKE '%x%'`` can't seek an index, and MariaDB plans ``SELECT * ... WHERE col LIKE '%x%'``
    as a scan of the whole table, message bodies included. Selecting only the primary key
    instead lets it scan the (small) index on this column. So on MySQL the lookup first
    fetches the matching ids that way and then filters on ``pk IN (...)``. Give the field
    ``db_index=True``.
    """


class AddressField(IndexedCharField):
    pass


@IndexedCharField.register_lookup
class IndexedIContains(IContains):
    lookup_name = 'icontains'

    def as_mysql(self, compiler, connection):
        if (not isinstance(self.lhs, Col) or not self.rhs_is_direct_value()
                or not isinstance(self.rhs, str)):
            return super().as_sql(compiler, connection)

        model = self.lhs.target.model
        qn = connection.ops.quote_name
        pk_column = model._meta.pk.column
        with connection.cursor() as cursor:
            cursor.execute(
                'SELECT {pk} FROM {table} WHERE {col} LIKE %s LIMIT %s'.format(
                    pk=qn(pk_column), table=qn(model._meta.db_table),
                    col=qn(self.lhs.target.column)),
                ['%' + connection.ops.prep_for_like_query(self.rhs) + '%',
                 MAX_PREFETCHED_IDS + 1])
            ids = [row[0] for row in cursor.fetchall()]

        if len(ids) > MAX_PREFETCHED_IDS:
            return super().as_sql(compiler, connection)
        if not ids:
            return '0 = 1', []
        pk_sql = '{}.{}'.format(qn(self.lhs.alias), qn(pk_column))
        return '{} IN ({})'.format(pk_sql, ', '.join(['%s'] * len(ids))), ids
