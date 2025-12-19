"""
Custom admin filters for Event model.
"""
from django.contrib import admin
from django.utils import timezone
from datetime import timedelta, datetime


class DateRangeFilter(admin.SimpleListFilter):
    """
    Custom filter for date ranges in Event admin.
    """
    title = "date range"
    parameter_name = "date_range"

    def lookups(self, request, model_admin):
        """
        Return a list of tuples. The first element in each
        tuple is the coded value for the option that will
        appear in the URL query. The second element is the
        human-readable name for the option that will appear
        in the right sidebar.
        """
        return (
            ("today", "Today"),
            ("yesterday", "Yesterday"),
            ("last_7_days", "Last 7 days"),
            ("last_30_days", "Last 30 days"),
            ("this_month", "This month"),
            ("last_month", "Last month"),
            ("this_year", "This year"),
        )

    def queryset(self, request, queryset):
        """
        Returns the filtered queryset based on the value
        provided in the query string and retrievable via
        `self.value()`.
        """
        if not self.value():
            return queryset

        now = timezone.now()
        today = now.date()
        start_of_today = timezone.make_aware(
            datetime.combine(today, datetime.min.time())
        )
        end_of_today = timezone.make_aware(
            datetime.combine(today, datetime.max.time())
        )

        if self.value() == "today":
            return queryset.filter(timestamp__gte=start_of_today)

        if self.value() == "yesterday":
            yesterday = today - timedelta(days=1)
            start_of_yesterday = timezone.make_aware(
                datetime.combine(yesterday, datetime.min.time())
            )
            end_of_yesterday = timezone.make_aware(
                datetime.combine(yesterday, datetime.max.time())
            )
            return queryset.filter(
                timestamp__gte=start_of_yesterday, timestamp__lte=end_of_yesterday
            )

        if self.value() == "last_7_days":
            return queryset.filter(timestamp__gte=now - timedelta(days=7))

        if self.value() == "last_30_days":
            return queryset.filter(timestamp__gte=now - timedelta(days=30))

        if self.value() == "this_month":
            start_of_month = timezone.make_aware(
                datetime.combine(
                    today.replace(day=1), datetime.min.time()
                )
            )
            return queryset.filter(timestamp__gte=start_of_month)

        if self.value() == "last_month":
            first_of_this_month = today.replace(day=1)
            last_month = (first_of_this_month - timedelta(days=1)).replace(day=1)
            start_of_last_month = timezone.make_aware(
                datetime.combine(last_month, datetime.min.time())
            )
            end_of_last_month = timezone.make_aware(
                datetime.combine(first_of_this_month - timedelta(days=1), datetime.max.time())
            )
            return queryset.filter(
                timestamp__gte=start_of_last_month, timestamp__lte=end_of_last_month
            )

        if self.value() == "this_year":
            start_of_year = timezone.make_aware(
                datetime.combine(today.replace(month=1, day=1), datetime.min.time())
            )
            return queryset.filter(timestamp__gte=start_of_year)

        return queryset

