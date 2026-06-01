from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'display_name', 'avatar_url', 'role', 'created_at']
        read_only_fields = ['id', 'email', 'display_name', 'avatar_url', 'role', 'created_at']

class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['display_name']

    def validate_display_name(self, value):
        value = value.strip()
        if len(value) < 1:
            raise serializers.ValidationError("Display name cannot be empty.")
        if len(value) > 150:
            raise serializers.ValidationError("Display name is too long.")
        return value
