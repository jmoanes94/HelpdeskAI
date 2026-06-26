"""Seed demo data for development and portfolio demos."""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from knowledge.models import Article, Category, Subcategory, Tag

User = get_user_model()


class Command(BaseCommand):
  help = 'Seed demo users, categories, and sample articles'

  def handle(self, *args, **options):
    # Demo accounts — passwords are reset each run so README credentials always work.
    demo_users = [
      ('admin', 'admin123', {
        'email': 'admin@helpdesk.local',
        'role': User.Role.ADMIN,
        'is_staff': True,
        'is_superuser': True,
      }),
      ('staff', 'staff123', {
        'email': 'staff@helpdesk.local',
        'role': User.Role.SUPPORT_STAFF,
        'is_staff': True,
      }),
      ('employee', 'employee123', {
        'email': 'employee@helpdesk.local',
        'role': User.Role.EMPLOYEE,
      }),
      ('manager', 'manager123', {
        'email': 'manager@helpdesk.local',
        'role': User.Role.KNOWLEDGE_MANAGER,
        'is_staff': True,
      }),
    ]
    for username, password, defaults in demo_users:
      user, _ = User.objects.get_or_create(username=username, defaults=defaults)
      user.set_password(password)
      for key, value in defaults.items():
        setattr(user, key, value)
      user.save()

    staff = User.objects.get(username='staff')

    # Categories
    it_cat, _ = Category.objects.get_or_create(
      name='IT Support',
      defaults={'description': 'Technical support and troubleshooting guides'},
    )
    hr_cat, _ = Category.objects.get_or_create(
      name='HR & Policies',
      defaults={'description': 'Human resources policies and procedures'},
    )

    Subcategory.objects.get_or_create(
      name='Password & Access',
      category=it_cat,
      defaults={'description': 'Password resets and account access'},
    )
    Subcategory.objects.get_or_create(
      name='Software',
      category=it_cat,
      defaults={'description': 'Software installation and usage'},
    )
    benefits_sub, _ = Subcategory.objects.get_or_create(
      name='Employee Benefits',
      category=hr_cat,
      defaults={'description': 'Health insurance, wellness, and company benefits'},
    )

    # Tags
    password_tag, _ = Tag.objects.get_or_create(name='password')
    vpn_tag, _ = Tag.objects.get_or_create(name='vpn')
    policy_tag, _ = Tag.objects.get_or_create(name='policy')
    benefits_tag, _ = Tag.objects.get_or_create(name='benefits')
    bupa_tag, _ = Tag.objects.get_or_create(name='bupa')

    articles_data = [
      {
        'title': 'How to Reset Your Password',
        'content': '<h2>Password Reset Guide</h2><p>To reset your password, go to the login page and click "Forgot Password". Enter your email address and follow the instructions in the reset email. Passwords must be at least 8 characters with one uppercase letter and one number.</p><p>If you do not receive the email within 5 minutes, check your spam folder or contact IT support.</p>',
        'category': it_cat,
        'tags': [password_tag],
        'status': Article.Status.PUBLISHED,
        'is_featured': True,
      },
      {
        'title': 'VPN Setup Guide',
        'content': '<h2>Connecting to Company VPN</h2><p>Download the VPN client from the company portal. Install the application and enter your corporate credentials. Select the nearest server location for best performance.</p><p>For troubleshooting, ensure your firewall allows VPN traffic on port 443.</p>',
        'category': it_cat,
        'tags': [vpn_tag],
        'status': Article.Status.PUBLISHED,
        'is_featured': True,
      },
      {
        'title': 'Remote Work Policy',
        'content': '<h2>Remote Work Guidelines</h2><p>Employees may work remotely up to 3 days per week with manager approval. Ensure you have a secure internet connection and follow all data security policies while working from home.</p>',
        'category': hr_cat,
        'tags': [policy_tag],
        'status': Article.Status.PUBLISHED,
        'is_featured': False,
      },
      {
        'title': 'Email Configuration on Mobile',
        'content': '<h2>Mobile Email Setup</h2><p>Open your email app and add a new Exchange/Office 365 account. Enter your work email and password. The server settings will be auto-detected.</p>',
        'category': it_cat,
        'tags': [],
        'status': Article.Status.PUBLISHED,
        'is_featured': False,
      },
      {
        'title': 'Leave Request Process',
        'content': '<h2>Requesting Time Off</h2><p>Submit leave requests through the HR portal at least 2 weeks in advance. Your manager will receive a notification to approve or deny the request.</p>',
        'category': hr_cat,
        'tags': [policy_tag],
        'status': Article.Status.DRAFT,
        'is_featured': False,
      },
      {
        'title': 'What is BUPA?',
        'excerpt': (
          'BUPA (British United Provident Association) is an international '
          'healthcare organisation that provides private health insurance, '
          'dental care, hospitals, and clinics to individuals and employers.'
        ),
        'content': (
          '<h2>Overview</h2>'
          '<p><strong>BUPA</strong> stands for the <strong>British United Provident Association</strong>. '
          'It is one of the world\'s largest international healthcare companies, founded in the UK in 1947. '
          'BUPA provides private medical insurance, dental services, care homes, and runs hospitals and clinics '
          'in countries including the UK, Australia, Spain, Poland, and Chile.</p>'
          '<h2>What does BUPA do?</h2>'
          '<p>BUPA\'s main services include:</p>'
          '<ul>'
          '<li><strong>Health insurance</strong> — covers consultations, diagnostics, treatment, and hospital stays</li>'
          '<li><strong>Dental care</strong> — routine check-ups, treatments, and specialist dental services</li>'
          '<li><strong>Hospitals and clinics</strong> — BUPA operates its own facilities and partners with a network of providers</li>'
          '<li><strong>Wellbeing and mental health</strong> — access to counselling, health assessments, and wellness programmes</li>'
          '</ul>'
          '<h2>BUPA and your workplace</h2>'
          '<p>Many employers offer BUPA as part of their employee benefits package. If your company provides BUPA cover, '
          'you typically receive a membership number and access to the BUPA website or app to find approved consultants, '
          'submit claims, and check what your policy covers.</p>'
          '<p>Common employee questions include:</p>'
          '<ul>'
          '<li>How to register for BUPA cover after joining the company</li>'
          '<li>What treatments and specialists are included in your plan</li>'
          '<li>How to make a claim or get pre-authorisation for treatment</li>'
          '<li>Adding dependants (partner or children) to your policy</li>'
          '</ul>'
          '<h2>Key facts</h2>'
          '<ul>'
          '<li>BUPA is a <strong>not-for-profit</strong> organisation in the UK — profits are reinvested into healthcare services</li>'
          '<li>It serves millions of members worldwide across individual and corporate plans</li>'
          '<li>BUPA is separate from the NHS; it offers <strong>private healthcare</strong> that complements or supplements public services</li>'
          '</ul>'
          '<h2>Need help with your BUPA cover?</h2>'
          '<p>For policy-specific questions (coverage limits, claims, or adding family members), contact HR or your benefits administrator. '
          'For medical or claims support, use the BUPA member helpline or online portal listed on your membership documents.</p>'
        ),
        'category': hr_cat,
        'subcategory': benefits_sub,
        'tags': [benefits_tag, bupa_tag, policy_tag],
        'status': Article.Status.PUBLISHED,
        'is_featured': True,
      },
    ]

    for data in articles_data:
      tags = data.pop('tags')
      article, created = Article.objects.get_or_create(
        title=data['title'],
        defaults={**data, 'author': staff},
      )
      if created:
        for tag in tags:
          article.tags.add(tag)

    self.stdout.write(self.style.SUCCESS('Demo data seeded successfully.'))
    self.stdout.write('  admin / admin123 (Admin)')
    self.stdout.write('  manager / manager123 (Knowledge Manager)')
    self.stdout.write('  staff / staff123 (Support Staff)')
    self.stdout.write('  employee / employee123 (Employee)')
