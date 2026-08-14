from rest_framework import serializers

from apps.teachers.models import TeacherProfile
from .models import AcademicSession, Term, ClassLevel, ClassStream, Course, CourseAssignment


class AcademicSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicSession
        fields = ('id', 'name', 'start_date', 'end_date', 'is_current')


class TermSerializer(serializers.ModelSerializer):
    session = serializers.PrimaryKeyRelatedField(queryset=AcademicSession.objects.all())

    class Meta:
        model = Term
        fields = ('id', 'session', 'name', 'start_date', 'end_date', 'is_current')


class ClassLevelSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClassLevel
        fields = ('id', 'name', 'code')


class ClassStreamSerializer(serializers.ModelSerializer):
    class_level = serializers.PrimaryKeyRelatedField(queryset=ClassLevel.objects.all())

    class Meta:
        model = ClassStream
        fields = ('id', 'class_level', 'name', 'room_number')


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ('id', 'code', 'title', 'description', 'credit_hours')


class CourseAssignmentSerializer(serializers.ModelSerializer):
    teacher = serializers.PrimaryKeyRelatedField(queryset=TeacherProfile.objects.all(), required=True)
    course = serializers.PrimaryKeyRelatedField(queryset=Course.objects.all())
    stream = serializers.PrimaryKeyRelatedField(queryset=ClassStream.objects.all())
    term = serializers.PrimaryKeyRelatedField(queryset=Term.objects.all())

    class Meta:
        model = CourseAssignment
        fields = ('id', 'teacher', 'course', 'stream', 'term')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # defer setting teacher queryset until runtime to avoid import issues
        from django.apps import apps
        TeacherProfile = apps.get_model('teachers', 'TeacherProfile')
        self.fields['teacher'].queryset = TeacherProfile.objects.all()

    def validate(self, data):
        # unique_together enforced at DB but give friendly message
        if CourseAssignment.objects.filter(teacher=data['teacher'], course=data['course'], stream=data['stream'], term=data['term']).exists():
            raise serializers.ValidationError('This teacher is already assigned to this course/stream/term.')
        return data
