:: This is an example you can edit and use
:: There are numerous parameters you can set, please check Help and Examples folder

@echo off
cd %~dp0
cls

SRBMiner-MULTI.exe --algorithm randomsnap --pool snap-eu.luckypool.io:5110 --wallet snap-wallet
pause