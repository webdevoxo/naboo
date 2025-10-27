<?php

$hash = $argv[2];
$password = $argv[1];

$verified = password_verify($password, $hash);

echo $verified;
