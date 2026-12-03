# aimdk_msgs (subset)

AgiBot's ROS 2 message package for the X2, cut down to the definitions this project uses.

- **Source:** AgiBot AimDK X2 SDK v1.1.0 (`aimdk v1.1.0-gfaf4c94`), folder `src/aimdk_msgs/interface/`. The SDK is downloaded from AgiBot's developer documentation site.
- **Copied unchanged:** 14 of the SDK's 121 `.msg`/`.srv` files, in the same folders. Only `package.xml` and `CMakeLists.txt` are ours.
- **Licence:** AgiBot's `package.xml` says `TODO: License declaration`, and the SDK has no licence file for this package. The definitions are here only so the project builds from a fresh clone. They will be removed if AgiBot objects.

## Why a copy works with the real robot

On ROS 2 Humble, a message type is identified by its package name, its message name and its fields. Humble has no type hash; that arrived in Iron. So these unchanged files, in a package also called `aimdk_msgs`, are the same types the robot's motion controller (MC) uses. Do not rename the package or edit a field.

## Files

| Interface | Used for | Slice |
|---|---|---|
| `McLocomotionVelocity.msg` | Walking command: forward, sideways and turning speed | X2 |
| `SetMcInputSource.srv` | Registers our program as an input source of the MC | X8 |
| `SetMcAction.srv` | Puts the robot in its walking mode | X8 |
| 11 more | What the 3 above contain: `MessageHeader`, `CommonRequest`, `CommonResponse`, `CommonState`, `CommonTaskResponse`, `RequestHeader`, `ResponseHeader`, `McInputAction`, `McInputSource`, `McAction`, `McActionCommand` | X2 |

## Checking the copy, or adding a file

From the repository folder, with `SDK` set to the SDK's root folder, list the files that differ from the SDK. The output should be empty:

```bash
cd src/aimdk_msgs/interface && find . -type f ! -exec cmp -s {} "$SDK/src/aimdk_msgs/interface/{}" \; -print
```

To add an interface, copy it and every AgiBot type it uses, unchanged, keeping the folder. Then rebuild with `make ws`.
