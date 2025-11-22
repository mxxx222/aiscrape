#!/bin/bash

# Script to enable Screen Sharing on Mac Mini for use with Screens app

echo "Enabling Screen Sharing..."

sudo /System/Library/CoreServices/RemoteManagement/ARDAgent.app/Contents/Resources/kickstart -activate -configure -access -on -restart -agent

echo "Screen Sharing enabled. You can now connect from MacBook Pro using Screens app."

echo "To connect, open Screens on MacBook Pro, add the Mac Mini by name or IP, and connect."

echo "The Mac Mini's screen will be displayed in a window on MacBook Pro, which you can move to the LG monitor."