from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.shortcuts import get_object_or_404

from .models import Couple, CoupleInvitation
from .serializers import (
    UserRegistrationSerializer, UserLoginSerializer,
    UserSerializer, UserUpdateSerializer,
    CoupleSerializer, CoupleInvitationCreateSerializer,
    CoupleInvitationSerializer, CoupleAcceptInvitationSerializer
)

User = get_user_model()


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_permissions(self):
        if self.action in ['create', 'login']:
            return [permissions.AllowAny()]
        return super().get_permissions()
    
    def get_serializer_class(self):
        if self.action == 'create':
            return UserRegistrationSerializer
        elif self.action == 'partial_update':
            return UserUpdateSerializer
        return UserSerializer
    
    def get_object(self):
        pk = self.kwargs.get('pk')
        if pk == 'me':
            return self.request.user
        return get_object_or_404(User, pk=pk)
    
    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def register(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def login(self, request):
        serializer = UserLoginSerializer(data=request.data)
        if serializer.is_valid():
            username = serializer.validated_data['username']
            user = User.objects.get(username=username)
            return Response(UserSerializer(user).data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def profile(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
    
    @action(detail=False, methods=['patch'])
    def update_profile(self, request):
        serializer = UserUpdateSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(UserSerializer(request.user).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def search(self, request):
        query = request.query_params.get('q', '')
        if not query:
            return Response([])
        
        users = User.objects.filter(
            username__icontains=query
        ) | User.objects.filter(
            nickname__icontains=query
        )
        users = users.exclude(pk=request.user.pk).distinct()[:10]
        return Response(UserSerializer(users, many=True).data)


class CoupleViewSet(viewsets.ModelViewSet):
    queryset = Couple.objects.filter(is_active=True)
    serializer_class = CoupleSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_couple:
            return Couple.objects.none()
        return Couple.objects.filter(user1=user) | Couple.objects.filter(user2=user)
    
    @action(detail=False, methods=['get'])
    def my_couple(self, request):
        user = request.user
        if not user.is_couple:
            return Response({'detail': '您还没有配对'}, status=status.HTTP_404_NOT_FOUND)
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        if not couple:
            return Response({'detail': '配对信息不存在'}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = self.get_serializer(couple)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def create_invitation(self, request):
        serializer = CoupleInvitationCreateSerializer(
            data=request.data,
            context={'request': request}
        )
        if serializer.is_valid():
            invitation = serializer.save()
            return Response(
                CoupleInvitationSerializer(invitation).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def accept_invitation(self, request):
        serializer = CoupleAcceptInvitationSerializer(
            data=request.data,
            context={'request': request}
        )
        if serializer.is_valid():
            try:
                couple = serializer.save()
                return Response(
                    CoupleSerializer(couple, context={'request': request}).data,
                    status=status.HTTP_200_OK
                )
            except Exception as e:
                return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def my_invitations(self, request):
        user = request.user
        
        sent_invitations = CoupleInvitation.objects.filter(
            inviter=user, status='pending'
        )
        received_invitations = CoupleInvitation.objects.filter(
            invitee=user, status='pending'
        )
        
        return Response({
            'sent': CoupleInvitationSerializer(sent_invitations, many=True).data,
            'received': CoupleInvitationSerializer(received_invitations, many=True).data
        })
    
    @action(detail=False, methods=['post'])
    def decline_invitation(self, request):
        invitation_id = request.data.get('invitation_id')
        if not invitation_id:
            return Response(
                {'detail': '请提供邀请ID'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        invitation = get_object_or_404(CoupleInvitation, id=invitation_id)
        
        if invitation.invitee != request.user and invitation.inviter != request.user:
            return Response(
                {'detail': '您没有权限操作此邀请'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if invitation.status != 'pending':
            return Response(
                {'detail': '该邀请已被处理'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        invitation.status = 'declined'
        invitation.save(update_fields=['status'])
        
        if invitation.inviter == request.user:
            request.user.couple_invitation_code = None
            request.user.save(update_fields=['couple_invitation_code'])
        
        return Response({'status': 'success'})
    
    @action(detail=False, methods=['post'])
    def cancel_invitation(self, request):
        invitation_id = request.data.get('invitation_id')
        if not invitation_id:
            return Response(
                {'detail': '请提供邀请ID'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        invitation = get_object_or_404(CoupleInvitation, id=invitation_id)
        
        if invitation.inviter != request.user:
            return Response(
                {'detail': '您没有权限取消此邀请'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if invitation.status != 'pending':
            return Response(
                {'detail': '该邀请已被处理'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        invitation.status = 'declined'
        invitation.save(update_fields=['status'])
        
        request.user.couple_invitation_code = None
        request.user.save(update_fields=['couple_invitation_code'])
        
        return Response({'status': 'success'})
    
    @action(detail=False, methods=['patch'])
    def update_relationship(self, request):
        user = request.user
        if not user.is_couple:
            return Response(
                {'detail': '您还没有配对'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        allowed_fields = ['relationship_name', 'together_date', 'anniversary_date']
        data = {k: v for k, v in request.data.items() if k in allowed_fields}
        
        serializer = CoupleSerializer(couple, data=data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def breakup(self, request):
        user = request.user
        if not user.is_couple:
            return Response(
                {'detail': '您还没有配对'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        couple = (getattr(user, 'couple_as_user1', None) or 
                  getattr(user, 'couple_as_user2', None))
        
        if not couple:
            return Response(
                {'detail': '配对信息不存在'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        partner = couple.get_partner(user)
        
        couple.is_active = False
        couple.save(update_fields=['is_active'])
        
        user.is_couple = False
        user.save(update_fields=['is_couple'])
        
        if partner:
            partner.is_couple = False
            partner.save(update_fields=['is_couple'])
        
        return Response({'status': 'success'})
