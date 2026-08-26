from django.db import migrations, models
import django.db.models.deletion


def forwards(apps, schema_editor):
    Student = apps.get_model('students', 'StudentProfile')
    Semester = apps.get_model('academics', 'Semester')
    # Copy old admission_date FK -> new DateField (use semester.start_date)
    for sp in Student.objects.all():
        try:
            if getattr(sp, 'admission_date_id', None):
                sem = Semester.objects.filter(pk=sp.admission_date_id).first()
                if sem and getattr(sem, 'start_date', None):
                    sp.admission_date_temp = sem.start_date
                # Also set current_semester to the same FK to preserve receiver intent
                sp.current_semester_id = sp.admission_date_id
                sp.save()
        except Exception:
            # best-effort; skip problematic rows
            continue


def reverse(apps, schema_editor):
    Student = apps.get_model('students', 'StudentProfile')
    Semester = apps.get_model('academics', 'Semester')
    # Attempt to copy back from admission_date_temp -> admission_date FK by matching semester.start_date
    for sp in Student.objects.all():
        try:
            if getattr(sp, 'admission_date_temp', None):
                sem = Semester.objects.filter(start_date=sp.admission_date_temp).first()
                if sem:
                    sp.admission_date_id = sem.pk
                    sp.save()
        except Exception:
            continue


class Migration(migrations.Migration):

    dependencies = [
        ('academics', '0002_initial'),
        ('students', '0002_studentprofile_admission_date'),
    ]

    operations = [
        # 1) add a temporary DateField admission_date_temp
        migrations.AddField(
            model_name='studentprofile',
            name='admission_date_temp',
            field=models.DateField(null=True, blank=True),
        ),
        # 2) add the new current_semester FK
        migrations.AddField(
            model_name='studentprofile',
            name='current_semester',
            field=models.ForeignKey(on_delete=django.db.models.deletion.SET_NULL, related_name='students', blank=True, to='academics.semester', null=True),
        ),
        # 3) run data migration to populate temp field and current_semester
        migrations.RunPython(forwards, reverse),
        # 4) remove the old FK field (admission_date)
        migrations.RemoveField(
            model_name='studentprofile',
            name='admission_date',
        ),
        # 5) rename temp to admission_date
        migrations.RenameField(
            model_name='studentprofile',
            old_name='admission_date_temp',
            new_name='admission_date',
        ),
    ]
