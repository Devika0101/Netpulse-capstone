from django.db import models


class Device(models.Model):
	ROUTER = 'Router'
	SWITCH = 'Switch'
	SERVER = 'Server'
	DEVICE_TYPE_CHOICES = [
		(ROUTER, 'Router'),
		(SWITCH, 'Switch'),
		(SERVER, 'Server'),
	]

	ONLINE = 'Online'
	OFFLINE = 'Offline'
	STATUS_CHOICES = [
		(ONLINE, 'Online'),
		(OFFLINE, 'Offline'),
	]

	device_id = models.CharField(max_length=20, unique=True)
	device_name = models.CharField(max_length=100)
	device_type = models.CharField(max_length=10, choices=DEVICE_TYPE_CHOICES)
	ip_address = models.GenericIPAddressField()
	status = models.CharField(max_length=7, choices=STATUS_CHOICES, default=ONLINE)
	location = models.CharField(max_length=100)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ['device_id']

	def __str__(self):
		return f'{self.device_id} - {self.device_name}'
