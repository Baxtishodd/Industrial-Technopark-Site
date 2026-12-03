import logging

from django.db import DatabaseError, transaction
from django.db.models import Count, Max, Min, OuterRef, Q, Subquery
from django.utils.translation import get_language

from .models import SearchQueryLog


logger = logging.getLogger(__name__)


def normalize_search_query(query):
    return ' '.join(query.split()).casefold()


def record_search(query, result_count):
    try:
        with transaction.atomic():
            SearchQueryLog.objects.create(
                query=query,
                normalized_query=normalize_search_query(query),
                language=get_language() or '',
                result_count=result_count,
            )
    except DatabaseError:
        logger.warning('Could not record site search analytics.')


def group_searches(searches):
    latest = searches.filter(normalized_query=OuterRef('normalized_query')).order_by('-created_at', '-pk')
    return searches.values('normalized_query').annotate(
        total=Count('pk'),
        no_results=Count('pk', filter=Q(result_count=0)),
        first_seen=Min('created_at'),
        last_seen=Max('created_at'),
        query=Subquery(latest.values('query')[:1]),
        last_result_count=Subquery(latest.values('result_count')[:1]),
    )
