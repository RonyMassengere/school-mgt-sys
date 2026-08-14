from rest_framework import serializers
from .models import AttendanceRecord
from apps.students.models import StudentProfile


class AttendanceRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = AttendanceRecord
        fields = ('id', 'student', 'stream', 'date', 'status')

    def validate(self, data):
        # ensure uniqueness handled at DB, but check here too
        if AttendanceRecord.objects.filter(student=data['student'], stream=data['stream'], date=data['date']).exists():
            raise serializers.ValidationError('Attendance for this student/stream/date already exists')
        return data


class BulkAttendanceSerializer(serializers.Serializer):
    records = AttendanceRecordSerializer(many=True)

    def create(self, validated_data):
        recs = validated_data['records']
        created = []
        for r in recs:
            created.append(AttendanceRecord.objects.create(**r))
        return created
