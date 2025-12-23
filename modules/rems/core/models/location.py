from django.db import models


class County(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, unique=True)
    
    class Meta:
        app_label = "core"

    def __str__(self):
        return self.name


class SubCounty(models.Model):
    county = models.ForeignKey(County, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    
    class Meta:
        app_label = "core"

    def __str__(self):
        return f"{self.name}, {self.county.name}"


class Ward(models.Model):
    sub_county = models.ForeignKey(SubCounty, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    
    class Meta:
        app_label = "core"

    def __str__(self):
        return f"{self.name}, {self.sub_county.name}"


class Area(models.Model):  # Estate/Area
    ward = models.ForeignKey(Ward, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    
    class Meta:
        app_label = "core"

    def __str__(self):
        return f"{self.name}, {self.ward.name}"


class Locality(models.Model):  # Market naming
    area = models.ForeignKey(Area, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    google_place_id = models.CharField(max_length=255, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True)
    
    class Meta:
        app_label = "core"

    def __str__(self):
        return self.name
