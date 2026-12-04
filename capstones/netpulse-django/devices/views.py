from django.shortcuts import render
from django.db.models import Count, Q
from .models import Device


def dashboard(request):
	totals = Device.objects.aggregate(
		total=Count('id'),
		online=Count('id', filter=Q(status=Device.ONLINE)),
		offline=Count('id', filter=Q(status=Device.OFFLINE)),
		locations=Count('location', distinct=True),
	)
	return render(request, 'devices/dashboard.html', totals)


def device_list(request):
	devices = Device.objects.all()
	search = request.GET.get('q', '').strip()
	device_type = request.GET.get('device_type', '')
	status = request.GET.get('status', '')

	if search:
		devices = devices.filter(
			Q(device_name__icontains=search)
			| Q(device_id__icontains=search)
			| Q(ip_address__icontains=search)
			| Q(location__icontains=search)
		)
	valid_types = {value for value, _label in Device.DEVICE_TYPE_CHOICES}
	valid_statuses = {value for value, _label in Device.STATUS_CHOICES}
	if device_type in valid_types:
		devices = devices.filter(device_type=device_type)
	else:
		device_type = ''
	if status in valid_statuses:
		devices = devices.filter(status=status)
	else:
		status = ''

	return render(request, 'devices/device_list.html', {
		'devices': devices,
		'search': search,
		'selected_type': device_type,
		'selected_status': status,
		'device_types': Device.DEVICE_TYPE_CHOICES,
		'statuses': Device.STATUS_CHOICES,
	})
