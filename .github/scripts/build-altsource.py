import requests
import json
import os
import sys
from pathlib import Path
import plistlib
import copy

# Constants
temp_output = Path(os.getenv('OUTPUT'))
altsourcefolder = temp_output / "altsource"
altsourcefolder.mkdir(parents=True, exist_ok=True)
base = {}
news = {}
IOS_LAUNCHER_REPO = "geode-sdk/ios-launcher" # "geode-sdk/ios-launcher"
ROOT_DOMAIN = "https://ios-repo.geode-sdk.org" # "https://ios-repo.geode-sdk.org"


# now things

baseapp = {
    "name": "Geode",
    "bundleIdentifier": "com.geode.launcher",
    "developerName": "Geode SDK Team",
    "subtitle": "Geode, now on iOS!",
    "localizedDescription": "Geode, has come to iOS!",
    "iconURL": f"https://raw.githubusercontent.com/{IOS_LAUNCHER_REPO}/main/Icons/Default.png",
    "tintColor": "#272727",
    "category": "games",
    "screenshots": [
        {
            "imageURL": f"{ROOT_DOMAIN}/img/LauncherShotiPhone-1.png",
            "width": 1242,
            "height": 2208
        },
        {
            "imageURL": f"{ROOT_DOMAIN}/img/LauncherShotiPhone-2.png",
            "width": 2208,
            "height": 1242
        },
        {
            "imageURL": f"{ROOT_DOMAIN}/img/LauncherShotiPhone-3.png",
            "width": 2208,
            "height": 1242
        }
    ],
    "versions": [],
    "appPermissions": {}
}

with open("altsource/base.json", "r") as f:
    base = json.load(f)
with open("altsource/news.json", "r") as f:
    news = json.load(f)

# bases
main = copy.deepcopy(base)
pre = copy.deepcopy(base)
trollmain = copy.deepcopy(base)
trollpre = copy.deepcopy(base)

# app bases
mainapp = copy.deepcopy(baseapp)
preapp = copy.deepcopy(baseapp)
trollmainapp = copy.deepcopy(baseapp)
trollpreapp = copy.deepcopy(baseapp)

main["apps"].append(mainapp)
pre["apps"].append(preapp)
trollmain["apps"].append(trollmainapp)
trollpre["apps"].append(trollpreapp)

pre["name"] = "Geode (Pre-Release Source)"
preapp["name"] = "Geode (Pre-Release)"

trollmain["name"] = "Geode (TrollStore)"
trollpre["name"] = "Geode (TrollStore Pre-Release)"
trollpreapp["name"] = "Geode (Pre-Release)"

# Functions
def send_authenticated_request(url, headers=None):
    if headers is None:
        headers = {}
    headers['Authorization'] = f'Bearer {os.getenv("gh_token")}'
    headers['User-Agent'] = os.getenv('REPO_OWNER')
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    return response

# Main
releases = send_authenticated_request(f"https://api.github.com/repos/{IOS_LAUNCHER_REPO}/releases").json()

firstrel = True
firstprerel = True

# @todo should prolly make it so semver matches a regex or something idk
latestReleaseThatHasAVersionNumber = ""

for release in releases:
    v = release["tag_name"].split("v")
    if len(v) == 2 and not release["prerelease"]:
        latestReleaseThatHasAVersionNumber = v[1]
        break
    

for release in releases:
    #if release["prerelease"] and not release["tag_name"] == "nightly":
    #    continue
    if firstprerel or firstrel:
        entitlements = []
        privacy = {}
        entitlementsplist = plistlib.loads(requests.get(f"https://raw.githubusercontent.com/{IOS_LAUNCHER_REPO}/refs/tags/{release['tag_name']}/entitlements.xml").content)
        privacyplist = plistlib.loads(requests.get(f"https://raw.githubusercontent.com/{IOS_LAUNCHER_REPO}/refs/tags/{release['tag_name']}/Resources/Info.plist").content)

        entitlements = entitlementsplist.keys()
        for privacykey in privacyplist:
            if (privacykey.endswith("UsageDescription")):
                privacy[privacykey] = privacyplist[privacykey]
        if firstrel and not release["prerelease"]:
            firstrel = False
            mainapp["appPermissions"]["entitlements"] = list(entitlements)
            mainapp["appPermissions"]["privacy"] = privacy
        if firstprerel:
            firstprerel = False
            preapp["appPermissions"]["entitlements"] = list(entitlements)
            preapp["appPermissions"]["privacy"] = privacy
        
    makefile = requests.get(f"https://raw.githubusercontent.com/{IOS_LAUNCHER_REPO}/refs/tags/{release['tag_name']}/Makefile").text
    ver = {}
    ver["minOSVersion"] = makefile.split("\nTARGET := ")[1].split("\n")[0].split(":")[3]
    ver["localizedDescription"] = release["body"]

    if release["prerelease"] and release["tag_name"] == "nightly":
        ver["version"] = "99999999999.9.9" # hacky lmao
        ver["advertisedVersion"] = "nightly"
        ver["commit"] = release["body"][41:41+7]
        ver['localizedDescription'] = f"THIS WILL ALWAYS BE UPDATABLE. Nightly Commit {ver["commit"]}. Stable versions should be in changelog."
    else:
        ver["version"] = release["tag_name"].split("v")[1]

    ver["date"] = release["published_at"]

    trollver = copy.deepcopy(ver)
    
    for asset in release["assets"]:
        if asset["name"].endswith(".ipa"):
            ver["downloadURL"] = asset["browser_download_url"]
            ver["size"] = asset["size"]
        if asset["name"].endswith(".tipa"):
            trollver["downloadURL"] = asset["browser_download_url"]
            trollver["size"] = asset["size"]
    if not release["prerelease"]:
        mainapp["versions"].append(ver)
        trollmainapp["versions"].append(trollver)
    preapp["versions"].append(ver)
    trollpreapp["versions"].append(trollver)

main["news"] = [post for post in news["news"] if "onlyPreRelease" not in post or post["onlyPreRelease"] != True]
pre["news"] = copy.deepcopy(news["news"])
trollmain["news"] = main["news"]
trollpre["news"] = pre["news"]

for d in pre["news"]:
    if "onlyPreRelease" in d:
        d.pop("onlyPreRelease")

with open(altsourcefolder / "main.json", "w") as f:
    f.write(json.dumps(main, indent=4))
with open(altsourcefolder / "pre.json", "w") as f:
    f.write(json.dumps(pre, indent=4))
with open(altsourcefolder / "trollmain.json", "w") as f:
    f.write(json.dumps(trollmain, indent=4))
with open(altsourcefolder / "trollpre.json", "w") as f:
    f.write(json.dumps(trollpre, indent=4))
