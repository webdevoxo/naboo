#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Athour: Rambarun Komaljeet
# --------------------------------
import subprocess
from django.shortcuts import redirect
from .models import AuthUsers
from django.contrib.auth.models import User
import os


class PhpBackend:

    def authenticate(self, username=None, password=None):
        get_hash = AuthUsers.objects.filter(user=username)

        try:
            php_hash = [i.password for i in get_hash][0]
            is_superuser = int([i.super_access for i in get_hash][0])
            verified = int(self.check_php_user(password, php_hash))

            if verified:
                new_user = User(username=username)
                new_user.set_password(password)

                if is_superuser:
                    new_user.is_staff = True
                    new_user.is_superuser = True

                new_user.save()

                return new_user

        except Exception:
            redirect('reporting:reports')

        return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None

    def check_php_user(self, password, hash_is):
        php_file = os.path.join(os.path.dirname(__file__), 'authenticate.php')

        # Using subprocess.check_output since naboo server has python 3.4
        # And 3.4 does not have run command.
        verify = subprocess.check_output(['php', php_file, password, hash_is])

        return verify


if __name__ == '__main__':
    # Use below in python 3.5
    x = subprocess.run(['php', './authenticate.php', 'a', 'b'],
                        stdout=subprocess.PIPE)
