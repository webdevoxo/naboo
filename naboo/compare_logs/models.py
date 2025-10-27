#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Athour: Rambarun Komaljeet
# --------------------------------
from django.db import models


class Users(models.Model):
    username = models.CharField(unique=True, max_length=20)

    class Meta:
        managed = False
        db_table = 'users'

    @staticmethod
    def get_primary_team(username='%'):
        sql = '''SELECT users.id,
client.name,
users.username
FROM
client,
users,
userteam,
team
WHERE
client.id = team.client_id
AND
team.id = userteam.team_id
AND
users.id = userteam.user_id
AND
userteam.position = 1
AND
users.username LIKE %(username)s'''

        params = {'username': username}
        primary_teams_object = Users.objects.using('flowrpack').raw(sql,
                                                                    params)

        teams = []

        for i in primary_teams_object:
            if i.name not in teams:
                teams.append(i.name)

        if teams:
            return teams

        return None


class Profiles(models.Model):
    user = models.ForeignKey(Users, on_delete=models.PROTECT)
    lastname = models.CharField(max_length=50)
    firstname = models.CharField(max_length=50)

    class Meta:
        managed = False
        db_table = 'profiles'

    def __str__(self):
        return self.lastname
