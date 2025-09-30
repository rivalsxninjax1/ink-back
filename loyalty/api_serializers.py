from __future__ import annotations

from rest_framework import serializers
from loyalty.models import LoyaltyProfile, LoyaltyRank, LoyaltyPointsLedger


class LoyaltyRankSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        tip = attrs.get('tip_cents', getattr(self.instance, 'tip_cents', 0))
        earn = attrs.get('earn_points_per_currency', getattr(self.instance, 'earn_points_per_currency', 1))
        burn = attrs.get('burn_cents_per_point', getattr(self.instance, 'burn_cents_per_point', 1))
        errors = {}
        try:
            if tip is not None and int(tip) < 0:
                errors['tip_cents'] = 'Must be >= 0'
        except Exception:
            errors['tip_cents'] = 'Invalid integer'
        try:
            # Ensure > 0 for earn ratio
            if earn is not None and float(earn) <= 0:
                errors['earn_points_per_currency'] = 'Must be > 0'
        except Exception:
            errors['earn_points_per_currency'] = 'Invalid number'
        try:
            if burn is not None and int(burn) <= 0:
                errors['burn_cents_per_point'] = 'Must be > 0'
        except Exception:
            errors['burn_cents_per_point'] = 'Invalid integer'
        if errors:
            raise serializers.ValidationError(errors)
        return attrs
    class Meta:
        model = LoyaltyRank
        fields = [
            'id', 'code', 'name', 'tip_cents', 'earn_points_per_currency', 'burn_cents_per_point', 'is_active', 'sort_order'
        ]


class LoyaltyPointsLedgerSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoyaltyPointsLedger
        fields = ['id', 'profile', 'delta', 'type', 'reason', 'reference', 'created_by', 'created_at']
        read_only_fields = ['id', 'created_by', 'created_at']


class LoyaltyProfileSerializer(serializers.ModelSerializer):
    rank = LoyaltyRankSerializer(read_only=True)
    rank_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = LoyaltyProfile
        fields = ['id', 'user', 'rank', 'rank_id', 'points', 'notes']
        read_only_fields = ['id', 'user', 'points']

    def update(self, instance, validated_data):
        rid = validated_data.pop('rank_id', None)
        # Non-staff cannot change rank
        request = self.context.get('request')
        if rid is not None and request and not getattr(request.user, 'is_staff', False):
            raise serializers.ValidationError({'rank_id': 'Only staff can change rank'})
        for k, v in validated_data.items():
            setattr(instance, k, v)
        if rid is not None:
            instance.rank_id = rid or None
        instance.save()
        return instance
