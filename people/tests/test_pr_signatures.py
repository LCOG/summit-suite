import datetime

from django.contrib.auth.models import User
from django.test import TestCase

from people.models import Employee, PerformanceReview, Signature


class BaseEmailRemindersTestCase(TestCase):
    def setUp(self):
        employee_user = User.objects.create(
            username="employee", first_name="Employee", last_name="Person",
            email="employee@lcog-or.gov"
        )
        manager_user = User.objects.create(
            username="manager", first_name="Manager", last_name="Person",
            email="manager@lcog-or.gov"
        )
        manager2_user = User.objects.create(
            username="manager2", first_name="Manager2", last_name="Person",
            email="manager2@lcog-or.gov"
        )
        program_manager_user = User.objects.create(
            username="programmanager", first_name="Program",
            last_name="Manager", email="programmanager@lcog-or.gov"
        )
        deputy_director_user = User.objects.create(
            username="deputydirector", first_name="Deputy",
            last_name="Director", email="deputydirector@lcog-or.gov"
        )
        division_director_user = User.objects.create(
            username="divisiondirector", first_name="Division",
            last_name="Director", email="divisiondirector@lcog-or.gov"
        )
        hr_manager_user = User.objects.create(
            username="hrmanager", first_name="HR", last_name="Manager",
            email="hrmanager@lcog-or.gov"
        )
        hr_manager2_user = User.objects.create(
            username="hrmanager2", first_name="HR2", last_name="Manager",
            email="hrmanager2@lcog-or.gov"
        )
        executive_director_user = User.objects.create(
            username="executivedirector", first_name="Executive",
            last_name="Director", email="executivedirector@lcog-or.gov"
        )
        executive_director2_user = User.objects.create(
            username="executivedirector2", first_name="Executive2",
            last_name="Director", email="executivedirector2@lcog-or.gov"
        )

        self.employee_employee = Employee.objects.create(user=employee_user)
        self.manager_employee = Employee.objects.create(user=manager_user)
        self.manager2_employee = Employee.objects.create(user=manager2_user)
        self.program_manager_employee = Employee.objects.create(
            user=program_manager_user
        )
        self.deputy_director_employee = Employee.objects.create(
            user=deputy_director_user
        )
        self.division_director_employee = Employee.objects.create(
            user=division_director_user, is_division_director=True
        )
        self.hr_manager_employee = Employee.objects.create(
            user=hr_manager_user, is_hr_manager=True
        )
        self.hr_manager2_employee = Employee.objects.create(
            user=hr_manager2_user
        )
        self.executive_director_employee = Employee.objects.create(
            user=executive_director_user, is_executive_director=True
        )
        self.executive_director2_employee = Employee.objects.create(
            user=executive_director2_user
        )

        self.employee_employee.manager = self.manager_employee
        self.manager_employee.manager = self.program_manager_employee
        self.manager2_employee.manager = self.program_manager_employee
        self.program_manager_employee.manager = self.deputy_director_employee
        self.deputy_director_employee.manager = self.division_director_employee
        self.division_director_employee.manager = \
            self.executive_director_employee
        self.hr_manager_employee.manager = self.executive_director_employee
        self.hr_manager2_employee.manager = self.executive_director_employee
        self.employee_employee.save()
        self.manager_employee.save()
        self.manager2_employee.save()
        self.program_manager_employee.save()
        self.deputy_director_employee.save()
        self.division_director_employee.save()
        self.hr_manager_employee.save()
        self.hr_manager2_employee.save()


class PRSignaturesTestCase(BaseEmailRemindersTestCase):
    
    def test_all_signatures_load(self):
        pr = PerformanceReview.objects.create(
            status=PerformanceReview.EVALUATION_HR_PROCESSED,
            employee=self.employee_employee,
            period_start_date=datetime.date.today(),
            period_end_date=datetime.date.today(),
            effective_date=datetime.date.today() + datetime.timedelta(60),
            description_reviewed_employee=True,
            evaluation_type='P',
            step_increase='Y',
            top_step_bonus='Y'
        )
        Signature.objects.create(review=pr, employee=self.employee_employee)
        Signature.objects.create(
            review=pr, employee=self.manager_employee, is_manager=True
        )
        Signature.objects.create(
            review=pr, employee=self.program_manager_employee
        )
        Signature.objects.create(
            review=pr, employee=self.deputy_director_employee
        )
        Signature.objects.create(
            review=pr, employee=self.division_director_employee
        )
        Signature.objects.create(
            review=pr, employee=self.hr_manager_employee, is_hr=True
        )
        Signature.objects.create(
            review=pr, employee=self.executive_director_employee, is_ed=True
        )
        
        # Current signatures
        current_signatures = pr.all_required_signatures()
        # number_signed should be number of items in list with dates at [2]
        number_signed = sum(
            1 for sig in current_signatures if sig[2] is not None
        )
        self.assertEqual(number_signed, 7)

        # Update manager
        self.employee_employee.manager = self.manager2_employee
        self.employee_employee.save()

        # Refresh current signatures
        current_signatures = pr.all_required_signatures()
        number_signed = sum(
            1 for sig in current_signatures if sig[2] is not None
        )
        self.assertEqual(number_signed, 7)

        # Update HR manager
        self.hr_manager2_employee.is_hr_manager = True
        self.hr_manager2_employee.save()

        # Refresh current signatures
        current_signatures = pr.all_required_signatures()
        number_signed = sum(
            1 for sig in current_signatures if sig[2] is not None
        )
        self.assertEqual(number_signed, 7)

        # Update Executive Director
        self.executive_director2_employee.is_executive_director = True
        self.executive_director2_employee.save()
        self.division_director_employee.manager = \
            self.executive_director2_employee
        self.hr_manager_employee.manager = self.executive_director2_employee
        self.hr_manager2_employee.manager = self.executive_director2_employee
        self.division_director_employee.save()
        self.hr_manager_employee.save()
        self.hr_manager2_employee.save()

        # Refresh current signatures
        current_signatures = pr.all_required_signatures()
        number_signed = sum(
            1 for sig in current_signatures if sig[2] is not None
        )
        self.assertEqual(number_signed, 7)
