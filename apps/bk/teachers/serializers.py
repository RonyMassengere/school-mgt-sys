from rest_framework import serializers
from .models import TeacherProfile


class TeacherProfileSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source='user.id', read_only=True)

    class Meta:
        model = TeacherProfile
        fields = ('id', 'user', 'user_id', 'employee_number', 'qualification', 'department')


class AssignedCourseSerializer(serializers.Serializer):
    course_id = serializers.IntegerField()
    course_code = serializers.CharField()
    course_title = serializers.CharField()
    stream_id = serializers.IntegerField()
    stream_name = serializers.CharField()
    term_id = serializers.IntegerField()
    term_name = serializers.CharField()

    @staticmethod
    def from_assignment(obj):
        return {
            'course_id': obj.course.id,
            'course_code': obj.course.code,
            'course_title': obj.course.title,
            'stream_id': obj.stream.id,
            'stream_name': str(obj.stream),
            'term_id': obj.term.id,
            'term_name': obj.term.name,
        }
