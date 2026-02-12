from django.db import models


class Category(models.Model):
    nama = models.CharField(max_length=100)

    class Meta:
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.nama


class Menu(models.Model):
    nama = models.CharField(max_length=200)
    deskripsi = models.TextField(blank=True)
    harga = models.PositiveIntegerField()
    kategori = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='menus')
    gambar = models.ImageField(upload_to='menu/', blank=True, null=True)
    tersedia = models.BooleanField(default=True)
    tanggal_dibuat = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Menus'

    def __str__(self):
        return self.nama

    @property
    def harga_format(self):
        return f"Rp {self.harga:,.0f}".replace(",", ".")


class Table(models.Model):
    nomor_meja = models.PositiveIntegerField(unique=True)
    status = models.BooleanField(default=True, help_text='True=Kosong, False=Terisi')

    class Meta:
        ordering = ['nomor_meja']

    def __str__(self):
        return f"Meja {self.nomor_meja}"

    @property
    def status_label(self):
        return 'Kosong' if self.status else 'Terisi'


class Order(models.Model):
    STATUS_CHOICES = [
        ('aktif', 'Aktif'),
        ('selesai', 'Selesai'),
        ('dibatalkan', 'Dibatalkan'),
    ]

    table = models.ForeignKey(Table, on_delete=models.SET_NULL, null=True, related_name='orders')
    tanggal = models.DateTimeField(auto_now_add=True)
    total_harga = models.PositiveIntegerField(default=0)
    status_order = models.CharField(max_length=20, choices=STATUS_CHOICES, default='aktif')

    class Meta:
        ordering = ['-tanggal']

    def __str__(self):
        return f"Order #{self.pk} - Meja {self.table.nomor_meja if self.table else '-'}"

    def hitung_total(self):
        total = sum(item.subtotal for item in self.items.all())
        self.total_harga = total
        self.save(update_fields=['total_harga'])
        return total

    @property
    def total_format(self):
        return f"Rp {self.total_harga:,.0f}".replace(",", ".")


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu = models.ForeignKey(Menu, on_delete=models.CASCADE)
    jumlah = models.PositiveIntegerField(default=1)
    subtotal = models.PositiveIntegerField(default=0)

    def save(self, *args, **kwargs):
        self.subtotal = self.menu.harga * self.jumlah
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.menu.nama} x{self.jumlah}"
