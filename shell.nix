# SPDX-License-Identifier: Apache-2.0
let
  pkgs = import <nixpkgs> { config = { allowUnfree = true; android_sdk.accept_license = true; }; };
  android = pkgs.androidenv.composeAndroidPackages {
    platformVersions = [ "35" ];
    buildToolsVersions = [ "35.0.0" ];
    includeEmulator = false;
    includeNDK = false;
  };
in pkgs.mkShell {
  packages = [ pkgs.jdk17 pkgs.python3 pkgs.curl pkgs.util-linux android.androidsdk ];
  ANDROID_SDK_ROOT = "${android.androidsdk}/libexec/android-sdk";
}
