from django.core.management.base import BaseCommand

from devices.models import Device


SEED_DEVICES = [
    ('RTR-CHN-001', 'Chennai Edge Gateway', Device.ROUTER, '10.20.1.1', Device.ONLINE, 'Chennai'),
    ('RTR-BLR-001', 'Bengaluru Campus Gateway', Device.ROUTER, '10.20.2.1', Device.ONLINE, 'Bengaluru'),
    ('RTR-HYD-001', 'Hyderabad Distribution Gateway', Device.ROUTER, '10.20.3.1', Device.OFFLINE, 'Hyderabad'),
    ('RTR-CBE-001', 'Coimbatore Branch Gateway', Device.ROUTER, '10.20.4.1', Device.ONLINE, 'Coimbatore'),
    ('RTR-MUM-001', 'Mumbai Transit Gateway', Device.ROUTER, '10.20.5.1', Device.ONLINE, 'Mumbai'),
    ('SWT-CHN-001', 'Chennai Core Switch', Device.SWITCH, '10.20.1.2', Device.ONLINE, 'Chennai'),
    ('SWT-BLR-001', 'Bengaluru Access Switch', Device.SWITCH, '10.20.2.2', Device.ONLINE, 'Bengaluru'),
    ('SWT-HYD-001', 'Hyderabad Core Switch', Device.SWITCH, '10.20.3.2', Device.ONLINE, 'Hyderabad'),
    ('SWT-CBE-001', 'Coimbatore Floor Switch', Device.SWITCH, '10.20.4.2', Device.OFFLINE, 'Coimbatore'),
    ('SWT-MUM-001', 'Mumbai Aggregation Switch', Device.SWITCH, '10.20.5.2', Device.ONLINE, 'Mumbai'),
    ('SRV-CHN-001', 'Chennai Metrics Server', Device.SERVER, '10.20.1.10', Device.OFFLINE, 'Chennai'),
    ('SRV-BLR-001', 'Bengaluru DNS Server', Device.SERVER, '10.20.2.10', Device.ONLINE, 'Bengaluru'),
    ('SRV-HYD-001', 'Hyderabad Monitoring Server', Device.SERVER, '10.20.3.10', Device.ONLINE, 'Hyderabad'),
    ('SRV-CBE-001', 'Coimbatore Backup Server', Device.SERVER, '10.20.4.10', Device.OFFLINE, 'Coimbatore'),
    ('SRV-MUM-001', 'Mumbai Application Server', Device.SERVER, '10.20.5.10', Device.ONLINE, 'Mumbai'),
]


class Command(BaseCommand):
    help = 'Create the 15 NetPulse demonstration devices without changing existing records.'

    def handle(self, *args, **options):
        created_count = 0
        existing_count = 0
        for device_id, name, device_type, ip, status, location in SEED_DEVICES:
            _device, created = Device.objects.get_or_create(
                device_id=device_id,
                defaults={
                    'device_name': name,
                    'device_type': device_type,
                    'ip_address': ip,
                    'status': status,
                    'location': location,
                },
            )
            if created:
                created_count += 1
            else:
                existing_count += 1

        self.stdout.write(f'Created: {created_count}')
        self.stdout.write(f'Already existed: {existing_count}')
        self.stdout.write(f'Current total: {Device.objects.count()}')