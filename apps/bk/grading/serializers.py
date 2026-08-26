from rest_framework import serializers
from .models import GradeRecord
from apps.students.models import Enrollment


class GradeRecordSerializer(serializers.ModelSerializer):
    enrollment = serializers.PrimaryKeyRelatedField(queryset=Enrollment.objects.select_related('course_assignment__term').all())

    class Meta:
        model = GradeRecord
        fields = ('id', 'enrollment', 'ca_score', 'exam_score', 'total_score', 'grade_letter', 'remarks')
        read_only_fields = ('total_score', 'grade_letter')

    def validate(self, data):
        ca = data.get('ca_score', 0)
        exam = data.get('exam_score', 0)
        errors = {}
        if ca is not None and float(ca) > 40.0:
            errors['ca_score'] = ['CA score cannot exceed 40.0.']
        if exam is not None and float(exam) > 60.0:
            errors['exam_score'] = ['Exam score cannot exceed 60.0.']
        total = float(ca or 0) + float(exam or 0)
        if total > 100.0:
            errors['non_field_errors'] = ['Total score cannot exceed 100.0.']
        if errors:
            raise serializers.ValidationError(errors)
        # check term not closed
        term = data['enrollment'].course_assignment.term
        if getattr(term, 'is_closed', False):
            raise serializers.ValidationError('Cannot submit marks for a closed term.')
        return data


class BulkGradeUpsertSerializer(serializers.Serializer):
    records = GradeRecordSerializer(many=True)

    def create(self, validated_data):
        records_data = validated_data['records']
        created = []
        for item in records_data:
            enrollment = item['enrollment']
            ca = item.get('ca_score', 0)
            exam = item.get('exam_score', 0)
            gr, created_flag = GradeRecord.objects.update_or_create(
                enrollment=enrollment,
                defaults={'ca_score': ca, 'exam_score': exam, 'remarks': item.get('remarks', '')}
            )
            created.append(gr)
        return created
