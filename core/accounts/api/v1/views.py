from rest_framework import generics
from rest_framework.response import Response
from rest_framework import status
from .serializer import RegistationSerializer,CostumAuthTokenSerializer
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.authtoken.models import Token
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializer import CostumTokenObtainPairSerializer,ChangePasswordSerializer,ProfileSerializer
from ...models import User,Profile
from django.shortcuts import get_object_or_404
from .permissions import IsVerifiedOnly

class CostumDiscardAuthToken(APIView):
    permission_classes=[IsAuthenticated]
    def post(self,request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    
class RegistationApiView(generics.GenericAPIView):
    serializer_class=RegistationSerializer

    def post(self, request, *args, **kwargs):
        serializer=RegistationSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            data={
                "email":serializer.validated_data["email"]
            }
            return Response(data,status=status.HTTP_201_CREATED)
        return Response(serializer.errors,status=status.HTTP_400_BAD_REQUEST)

class CostumObtainAuthToken(ObtainAuthToken):
    serializer_class=CostumAuthTokenSerializer
    def post(self, request, *args, **kwargs):
        serializer=self.serializer_class(data=request.data,context={"request":request})
        serializer.is_valid(raise_exception=True)
        user=serializer.validated_data['user']
        token , created=Token.objects.get_or_create(user=user)
        return Response({
            "token":token.key,
            "user_id":user.pk,
            "email":user.email
        })



class CostumTokenObtainPairView(TokenObtainPairView):
    serializer_class=CostumTokenObtainPairSerializer


class ChangePasswordApiView(generics.UpdateAPIView):
    serializer_class=ChangePasswordSerializer
    model = User
    permission_classes = (IsAuthenticated,IsVerifiedOnly)
    http_method_names = ["put", "options"]

    def get_object(self, queryset=None):
        obj = self.request.user
        return obj

    def update(self, request, *args, **kwargs):
        self.object = self.get_object()
        serializer = self.get_serializer(data=request.data)

        if serializer.is_valid():
            # Check old password
            if not self.object.check_password(serializer.data.get("old_password")):
                return Response({"old_password": ["Wrong password."]}, status=status.HTTP_400_BAD_REQUEST)
            # set_password also hashes the password that the user will get
            self.object.set_password(serializer.data.get("new_password"))
            self.object.save()
            Token.objects.filter(user=self.object).delete()
            response = {
                'status': 'success',
                'code': status.HTTP_200_OK,
                'message': 'Password updated successfully',
                'data': []
            }

            return Response(response)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ProfileAPIView(generics.RetrieveAPIView):
    """
    getting a profile with serializer 
    """
    serializer_class=ProfileSerializer
    queryset=Profile.objects.all()
    permission_classes=(IsAuthenticated,IsVerifiedOnly)
    def get_object(self):
        queryset=self.queryset
        obj=get_object_or_404(queryset,user=self.request.user)
        self.check_object_permissions(self.request,obj)
        return obj