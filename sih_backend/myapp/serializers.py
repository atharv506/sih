# myapp/serializers.py
from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'user_type', 'company_name', 'student_college']

    def create(self, validated_data):
        user = User(
            username=validated_data['username'],
            email=validated_data['email'],
            user_type=validated_data['user_type'],
            company_name=validated_data.get('company_name'),
            student_college=validated_data.get('student_college'),
        )
        user.set_password(validated_data['password'])
        user.save()
        return user
