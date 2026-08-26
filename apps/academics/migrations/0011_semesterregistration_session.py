from django.db import migrations, models
import django.db.models.deletion


def populate_registration_sessions(apps, schema_editor):
    SemesterRegistration = apps.get_model('academics', 'SemesterRegistration')

    for registration in SemesterRegistration.objects.select_related('semester').iterator():
        registration.session_id = registration.semester.session_id
        registration.save(update_fields=['session'])


class Migration(migrations.Migration):

    dependencies = [
        ('academics', '0010_alter_curriculumunit_unique_together_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='semesterregistration',
            name='session',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='semester_registrations',
                to='academics.academicsession',
            ),
        ),
        migrations.RunPython(populate_registration_sessions, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name='semesterregistration',
            name='year_of_study',
        ),
        migrations.AlterField(
            model_name='semesterregistration',
            name='session',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='semester_registrations',
                to='academics.academicsession',
            ),
        ),
    ]