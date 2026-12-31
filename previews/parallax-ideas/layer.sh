#!/usr/bin/env bash
# usage: layer.sh <name>   one depth layer of the treehouse, edited from 1.png so every layer lines up
n=$1; O=/Volumes/Projects/Projects/dialcraft/previews/parallax-ideas; SP=/private/tmp/claude-501/-Users-calinbelut--claude-spares-spare-XWgKkN/9f62a36f-1a72-4b37-82af-4978ede90f8a/scratchpad
KEEP="Keep the same framing, size, scale, colours and cartoon style as the attached image; every kept element stays exactly where it is."
case $n in
far) P="Edit the attached cartoon image. Keep ONLY the far background: the warm sunset sky with clouds, the sun and the distant misty blue mountains, filling the whole frame edge to edge. REMOVE the window frame, the vines, the tree branches, the nearby forest trees, the blue bird and the wooden sign. $KEEP";;
mid) P="Edit the attached cartoon image. Keep ONLY the middle-ground forest: the rows of green cartoon trees and the low mist between the trees. Make EVERYTHING else plain flat magenta #FF00FF: the sky, the sun, the mountains, the window frame, the vines, the branches, the bird and the sign must all be flat magenta. $KEEP";;
near) P="Edit the attached cartoon image. Keep ONLY the near foreground: the big round wooden window frame, the tree trunk it is built on and all the green vines and leaves around it. The whole view through the window (sky, mountains, forest) and the area outside the frame corners must be plain flat magenta #FF00FF, and ALSO make the wooden sign with its chains and the blue bird flat magenta (removed). $KEEP";;
sign) P="Edit the attached cartoon image. Keep ONLY the hanging wooden sign with its two chains and the blue bird peeking in on the right. Make EVERYTHING else plain flat magenta #FF00FF: no window frame, no vines, no trees, no sky. The sign keeps its 10:09 carved digits. $KEEP";;
esac
$SP/gpt-edit.sh "$P" $O/tree/$n.png $O/1.png > $O/tree/log-$n.txt 2>&1
