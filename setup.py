#!/usr/bin/env python
"""
setup.py — One-shot project initializer.
Run this ONCE after installing requirements:
    cd backend
    python ../setup.py
"""
import os
import sys
import subprocess

BACKEND_DIR = os.path.join(os.path.dirname(__file__), 'backend')
AI_DIR = os.path.join(os.path.dirname(__file__), 'ai')

os.chdir(BACKEND_DIR)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cloud_project.settings')
sys.path.insert(0, BACKEND_DIR)


def run(cmd, cwd=None):
    print(f"\n$ {cmd}")
    result = subprocess.run(cmd, shell=True, cwd=cwd or BACKEND_DIR)
    if result.returncode != 0:
        print(f"⚠️  Command exited with code {result.returncode}")
    return result.returncode == 0


def main():
    print("=" * 55)
    print("  Cloud Security Project – Setup")
    print("=" * 55)

    # 1. Migrations
    print("\n[1/5] Running Django migrations...")
    run("python manage.py makemigrations detection")
    run("python manage.py migrate")

    # 2. Create superuser
    print("\n[2/5] Creating admin user (admin / admin123)...")
    django_setup_code = """
import django
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cloud_project.settings')
django.setup()
from django.contrib.auth.models import User
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
    print('Admin user created: admin / admin123')
else:
    print('Admin user already exists.')
"""
    with open('_tmp_setup.py', 'w') as f:
        f.write(django_setup_code)
    run("python _tmp_setup.py")
    os.remove('_tmp_setup.py')

    # 3. Collect static
    print("\n[3/5] Collecting static files...")
    run("python manage.py collectstatic --noinput 2>/dev/null || true")

    # 4. Generate sample logs
    print("\n[4/5] Generating sample AI logs...")
    run("python generate_logs.py", cwd=AI_DIR)

    # 5. Train model
    print("\n[5/5] Training Isolation Forest model...")
    run("python train_model.py", cwd=AI_DIR)

    print("\n" + "=" * 55)
    print("  ✅ Setup Complete!")
    print("=" * 55)
    print("""
Next steps:
  1. Start Django:
       cd backend
       python manage.py runserver

  2. Open frontend:
       Open frontend/login.html in your browser
       Login: admin / admin123

  3. (Optional) Start Ganache:
       ganache --port 7545
       cd blockchain && truffle compile && truffle migrate
       Then set CONTRACT_ADDRESS in backend/cloud_project/settings.py

  4. Upload logs:
       Go to Upload page → upload ai/logs.csv
       Click 'Run AI Detection'
       View Results & Blockchain pages
""")


if __name__ == '__main__':
    main()
