:: This is an example you can edit and use
:: There are numerous parameters you can set, please check Help and Examples folder

@echo off
cd %~dp0
cls

SRBMiner-MULTI.exe --algorithm xhash --pool parallax.luckypool.io:2200 --wallet parallax-wallet --algorithm blake3_decred --pool decred.cedric-crispin.com:4494 --wallet decred-wallet.worker
pause