import os
import re
import sys

BAD_SYMBOL= "$"
NEW_SYMBOL = "_"

def findAllFiles (folder):
    allFiles = set([])
    for pwd, dirs, files in os.walk(folder):
        for file in files:
            allFiles.add((pwd, file))
    return allFiles

def getFileTypes (files):
    types = set([])
    noTypeFiles = set([])
    for file in files:
        if not "." in file[1]:
            noTypeFiles.add(file)
            continue
        f : str = file[1]
        type = f[f.rfind("."):]
        types.add(type)
    if noTypeFiles:
        types.add("None")
    return types, noTypeFiles

def readConf (config):
    dic = {}
    for line in config:
        line = line.strip()
        if line == "" or re.findall(r"^//", line):
            continue
        if "#" in line:
            mod = re.match(r"^#([^ ]*) ", line).group(1)
        else:
            types = re.findall(r"(\.[^ ]*)", line)
            for type in types:
                dic.setdefault(type, []).append(mod)
    return dic

def checkOptions ():
    global parms, types
    p = parms
    toSet = {}
    mustHave = ["NAME", "IN"]
    if "..." in parms:
        autoFill = parms["..."]
    else:
        autoFill = []

    for mh in mustHave:
        if sum(mh in y for y in autoFill) > 1:
            print('ERROR: There is autofill "..." in more then one section')
            sys.exit()

    for type in types:
        if "..." in parms and not type in parms:
            parms.setdefault(type, []).extend(autoFill)
        elif "..." in parms:
            for fill in autoFill:
                if not (fill in parms[type] or fill[2:] in parms[type] or "NO" + fill in parms[type]):
                    parms.setdefault(type, []).append(fill)

        if not type in parms:
            toSet[type] = mustHave
        else:
            for m in mustHave:
                ch = parms[type]
                if not any(m in x for x in parms[type]):
                    toSet.setdefault(type, []).append(m)

    if "..." in parms: del parms["..."]
    if toSet.keys():
        print('ERROR: Add in config the next parms or add "..." in sections:')
        for k in toSet.keys():
            print(k + " : " + str(toSet[k]))
        sys.exit()

def getParmInList (parameter : str, isOrNo = True) -> list:
    global parms
    name = "NO" * (not isOrNo) + "replace" + parameter.upper()
    l = []
    for key in parms.keys():
        if name in parms[key]:
            l.append(key)
    return l

if __name__ == "__main__":
    args = sys.argv[1:]

    config = open("config", "r")
    parms = readConf(config)

    folder = args[0]

    files = findAllFiles(folder)
    types, noTypeFiles = getFileTypes(files)

    checkOptions()

    namesToChange = getParmInList("NAME", True)
    changeNames = set([])
    for file in files:
        f = file[1]
        type = f[f.rfind("."):]
        if BAD_SYMBOL in f and type in namesToChange:
            f2 = re.sub(re.escape(BAD_SYMBOL), NEW_SYMBOL, f)
            changeNames.add((file[0], f, f2))

    inFilesChange = getParmInList("IN", True)
    changeIn = set([])
    for file in files:
        f = file[1]
        type = f[f.rfind("."):]
        if type in inFilesChange:
            changeIn.add(file[0] + "/" + file[1])

    # =========================================

    badFiles = []

    t = 0
    l = len(changeIn)
    for file in changeIn:
        f = open(file, "r")
        try:
            text = f.read()
        except Exception as e:
            badFiles.append([file, e])
            continue
        finally:
            f.close()

        for place, old, new in changeNames:
            text = re.sub(re.escape(old), new, text)

        f = open(file, "w")
        f.write(text)
        f.close()

        t += 1
        print("rIN : " + str(round(t / l * 100, 1)) + "%")

    t = 0
    l = len(changeNames)
    for place, old, new in changeNames:
        os.rename(place + "/" + old, place + "/" + new)
        t += 1
        print("rNAME : " + str(round(t / l * 100, 1)) + "%")

    if badFiles:
        print("\n" + "Couldn't open next files".center(40, ".") + "\n")
        for a in badFiles:
            print(a[0])
            print(a[1])
            print("-----")