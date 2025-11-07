@echo off
title Genshin Skipper v4.9 (PowerShell)
cd /d %~dp0

rem silent banners removed per request

powershell.exe -NoLogo -ExecutionPolicy Bypass -Command "python .\dialog_skipper_v3.py"
