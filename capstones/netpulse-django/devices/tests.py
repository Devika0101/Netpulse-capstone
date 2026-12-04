from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Device


class DeviceModelTests(TestCase):
	def device_data(self, **overrides):
		data = {
			'device_id': 'RTR-TEST-01',
			'device_name': 'Test Edge Router',
			'device_type': Device.ROUTER,
			'ip_address': '10.20.1.1',
			'location': 'Chennai',
		}
		data.update(overrides)
		return data

	def test_status_defaults_to_online(self):
		device = Device.objects.create(**self.device_data())
		self.assertEqual(device.status, Device.ONLINE)

	def test_device_id_is_unique(self):
		Device.objects.create(**self.device_data())
		with self.assertRaises(IntegrityError):
			with transaction.atomic():
				Device.objects.create(**self.device_data(device_name='Duplicate'))

	def test_string_representation(self):
		device = Device.objects.create(**self.device_data())
		self.assertEqual(str(device), 'RTR-TEST-01 - Test Edge Router')

	def test_device_is_registered_with_admin(self):
		self.assertIn(Device, admin.site._registry)


class DeviceViewTests(TestCase):
	@classmethod
	def setUpTestData(cls):
		Device.objects.create(
			device_id='RTR-CHN-01', device_name='Chennai Edge Router',
			device_type=Device.ROUTER, ip_address='10.20.1.1',
			status=Device.ONLINE, location='Chennai',
		)
		Device.objects.create(
			device_id='SWT-BLR-01', device_name='Bengaluru Core Switch',
			device_type=Device.SWITCH, ip_address='10.20.2.1',
			status=Device.OFFLINE, location='Bengaluru',
		)
		Device.objects.create(
			device_id='SRV-CHN-01', device_name='Chennai Metrics Server',
			device_type=Device.SERVER, ip_address='10.20.1.10',
			status=Device.ONLINE, location='Chennai',
		)

	def test_dashboard_counts_are_database_backed(self):
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context['total'], 3)
		self.assertEqual(response.context['online'], 2)
		self.assertEqual(response.context['offline'], 1)
		self.assertEqual(response.context['locations'], 2)

	def test_dashboard_counts_empty_database(self):
		Device.objects.all().delete()
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.context['total'], 0)
		self.assertEqual(response.context['online'], 0)
		self.assertEqual(response.context['offline'], 0)
		self.assertEqual(response.context['locations'], 0)

	def test_inventory_lists_devices_and_admin_add_link(self):
		response = self.client.get(reverse('devices:device_list'))
		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Chennai Edge Router')
		self.assertContains(response, reverse('admin:devices_device_add'))

	def test_search_matches_name_id_ip_or_location(self):
		for term, expected in (
			('Metrics', 'SRV-CHN-01'),
			('SWT-BLR', 'SWT-BLR-01'),
			('10.20.2.1', 'SWT-BLR-01'),
			('Bengaluru', 'SWT-BLR-01'),
		):
			with self.subTest(term=term):
				response = self.client.get(reverse('devices:device_list'), {'q': term})
				self.assertEqual(list(response.context['devices'].values_list('device_id', flat=True)), [expected])

	def test_status_and_type_filters(self):
		response = self.client.get(reverse('devices:device_list'), {
			'status': Device.ONLINE,
			'device_type': Device.ROUTER,
		})
		self.assertEqual(list(response.context['devices'].values_list('device_id', flat=True)), ['RTR-CHN-01'])

	def test_invalid_filter_values_are_ignored(self):
		response = self.client.get(reverse('devices:device_list'), {
			'status': 'unknown',
			'device_type': 'unknown',
		})
		self.assertEqual(response.context['devices'].count(), 3)

	def test_empty_inventory_state(self):
		Device.objects.all().delete()
		response = self.client.get(reverse('devices:device_list'))
		self.assertContains(response, 'No devices match these filters')


class DeviceAdminTests(TestCase):
	@classmethod
	def setUpTestData(cls):
		cls.admin_user = get_user_model().objects.create_superuser(
			username='admin-test', email='admin-test@example.invalid', password='test-only-password',
		)
		Device.objects.create(
			device_id='RTR-ADMIN-01', device_name='Admin Search Router',
			device_type=Device.ROUTER, ip_address='10.77.0.1',
			status=Device.ONLINE, location='Chennai',
		)
		Device.objects.create(
			device_id='SWT-ADMIN-01', device_name='Admin Offline Switch',
			device_type=Device.SWITCH, ip_address='10.77.0.2',
			status=Device.OFFLINE, location='Bengaluru',
		)

	def setUp(self):
		self.client.force_login(self.admin_user)
		self.changelist_url = reverse('admin:devices_device_changelist')

	def test_admin_search_matches_id_name_and_ip(self):
		for term in ('RTR-ADMIN-01', 'Admin Search Router', '10.77.0.1'):
			with self.subTest(term=term):
				response = self.client.get(self.changelist_url, {'q': term})
				self.assertContains(response, 'RTR-ADMIN-01')
				self.assertNotContains(response, 'SWT-ADMIN-01')

	def test_admin_filters_by_device_type_and_status(self):
		response = self.client.get(self.changelist_url, {
			'device_type__exact': Device.SWITCH,
			'status__exact': Device.OFFLINE,
		})
		self.assertContains(response, 'SWT-ADMIN-01')
		self.assertNotContains(response, 'RTR-ADMIN-01')

	def test_admin_add_device_page_is_available_to_staff(self):
		response = self.client.get(reverse('admin:devices_device_add'))
		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'name="device_id"')


class SeedDevicesCommandTests(TestCase):
	def test_seed_is_idempotent_and_preserves_existing_records(self):
		from io import StringIO
		from django.core.management import call_command

		existing = Device.objects.create(
			device_id='RTR-CHN-001', device_name='Learner-edited router',
			device_type=Device.ROUTER, ip_address='10.99.0.1',
			status=Device.OFFLINE, location='Learner lab',
		)
		learner_device = Device.objects.create(
			device_id='LAB-LEARNER-01', device_name='Learner lab server',
			device_type=Device.SERVER, ip_address='10.99.0.10',
			status=Device.ONLINE, location='Learner lab',
		)
		first_output = StringIO()
		call_command('seed_devices', stdout=first_output)
		existing.refresh_from_db()
		learner_device.refresh_from_db()
		self.assertEqual(existing.device_name, 'Learner-edited router')
		self.assertEqual(learner_device.device_name, 'Learner lab server')
		self.assertEqual(Device.objects.count(), 16)
		self.assertIn('Created: 14', first_output.getvalue())
		self.assertIn('Already existed: 1', first_output.getvalue())
		self.assertIn('Current total: 16', first_output.getvalue())

		second_output = StringIO()
		call_command('seed_devices', stdout=second_output)
		self.assertEqual(Device.objects.count(), 16)
		self.assertIn('Created: 0', second_output.getvalue())
		self.assertIn('Already existed: 15', second_output.getvalue())

	def test_seeded_data_has_expected_distribution(self):
		from django.core.management import call_command

		call_command('seed_devices', verbosity=0)
		self.assertEqual(Device.objects.count(), 15)
		self.assertEqual(Device.objects.filter(status=Device.ONLINE).count(), 11)
		self.assertEqual(Device.objects.filter(status=Device.OFFLINE).count(), 4)
		self.assertEqual(Device.objects.values('location').distinct().count(), 5)
		for device_type, _label in Device.DEVICE_TYPE_CHOICES:
			self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)

	def test_seeded_data_supports_orm_filters(self):
		from django.core.management import call_command

		call_command('seed_devices', verbosity=0)
		self.assertEqual(Device.objects.filter(device_type=Device.ROUTER).count(), 5)
		self.assertEqual(Device.objects.filter(location='Chennai').count(), 3)
		self.assertEqual(Device.objects.filter(device_name__icontains='gateway').count(), 5)
