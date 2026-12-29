#!/usr/bin/env python3
"""Run everyday ImageMagick commands through both programs and grade how close the pictures are.

  python3 tests/compat/suite.py --reference /path/to/magick --bloodmagick build/bloodmagick

Grades, by the largest and the root mean square difference of any 16-bit sample:

  exact   no sample differs by more than half a 16-bit step
  equal   no sample differs by more than one 8-bit step, so 8-bit output matches or rounds one off
  close   RMS difference under 1%: the same picture to the eye
  drawn   vector drawing, whose edge pixels are smoothed differently, with an RMS difference under 3%
  mixed   a reduced palette, chosen or dithered differently, which when blurred is no further from
          the original (within a tenth) than ImageMagick's own result is
  known   listed under KNOWN below, with the reason
  FAR     anything else, including a different size, offset or exit code

compare.py checks `-resize` bit by bit; this checks breadth. It needs only Python 3.
"""
import argparse
import collections
import json
import math
import os
import re
import shlex
import struct
import subprocess
import sys
import tempfile
import zlib

COMMANDS = """
# inputs: A photo-like RGB, B smaller RGB, G gray, T RGB with alpha, L logo-like flat colours, M gray mask
# geometry
A -resize 50%
A -resize 70x70
A -resize 200x200^ -gravity center -extent 200x200
A -resize 40x40! -filter Point
A -filter Box -resize 37x29!
A -filter Hermite -resize 61x47!
A -filter Cubic -resize 61x47!
A -filter Gaussian -resize 61x47!
A -filter Quadratic -resize 200x150!
A -filter Robidoux -resize 61x47!
A -thumbnail 64x64
T -resize 45x31
T -thumbnail 64x64^ -gravity center -crop 64x64+0+0 +repage
P.gif -resize 50%
P.png -resize 50%
P.bmp -resize 50%
P.tif -resize 50%
G -resize 50%
G.jpg -resize 50%
G16.png -resize 50%
P.png -strip -resize 50%
P.png -crop 80x60+10+10 +repage -resize 50%
P.png -flip -resize 50%
P.gif -colorspace sRGB -resize 50%
P.png -colorspace sRGB -resize 50%
P.png -colorspace Gray -resize 50%
G -colorspace Gray -resize 50%
G -colorspace sRGB -resize 50%
anim.gif -coalesce -resize 50%
P.png -thumbnail 40x30
P.gif -thumbnail 40x30
G -thumbnail 40x30
A -scale 50%
A -scale 33x27!
A -scale 300%
T -scale 40x30!
A -sample 50%
A -sample 33x27!
A -sample 250x200!
A -crop 40x30+10+20
A -crop 40x30+10+20 +repage
A -gravity center -crop 50x50+0+0 +repage
A -gravity southeast -crop 50x40+5+3 +repage
A -crop 50%x50%+10+10 +repage
A -crop 32x32 +repage -append
A -crop 3x2@ +repage +append
A -crop 60x60-20-20
A -gravity center -crop 16:9 +repage
A -extent 160x140
A -background red -gravity center -extent 160x140
T -background blue -gravity north -extent 150x150
A -shave 10x5
A -background navy -splice 10x20+30+10
A -gravity south -background red -splice 0x18
A -chop 20x10+5+5
A -gravity east -chop 20x0
A -roll +20+10
A -roll -15-7
A -flip
A -flop
A -transpose
A -transverse
A -rotate 90
A -rotate 180
A -rotate 270
A -rotate -90
A -rotate 90>
A -background black -rotate 15
A -background white -rotate -33.5
T -background none -rotate 30
A -border 10x5
A -bordercolor red -border 7
T -bordercolor blue -border 5
T -bordercolor none -border 5
A -mattecolor gray60 -frame 10x10+3+2
L -trim
L -trim +repage
L -fuzz 10% -trim +repage
L -bordercolor white -border 20 -trim +repage
A -magnify
A -shear 20x0
A -virtual-pixel black -distort SRT 30
A -distort SRT 1.2,20
A -virtual-pixel white -distort Perspective '0,0,10,5 119,0,110,12 0,99,5,90 119,99,115,95'
A -virtual-pixel black -distort Affine '0,0 10,5 100,0 95,10 0,80 5,85'
A +distort SRT 25
A -virtual-pixel white -distort Arc 60
A -distort Barrel 0.1,0.05,0
A -virtual-pixel black -distort Polar 0
A -virtual-pixel black -distort DePolar 0
A -swirl 60
A -implode 0.3
A -background white -wave 5x40
A -repage 200x200+10+10 -flatten
A -page +20+10 -background yellow -flatten
A -transpose -flip -rotate 90
# colour
A -colorspace gray
A -colorspace Gray -colorspace sRGB
A -grayscale Rec601Luma
A -grayscale average
A -grayscale brightness
A -grayscale lightness
A -colorspace RGB -resize 50% -colorspace sRGB
A -colorspace HSL -channel B -evaluate multiply 0.5 +channel -colorspace sRGB
A -colorspace Lab -colorspace sRGB
A -colorspace HSB -separate -append
A -colorspace Lab -separate -append
A -colorspace YCbCr -separate -append
A -colorspace XYZ -separate -append
A -set colorspace RGB -colorspace sRGB
A -negate
T -negate
A -channel R -negate
A -channel RG -negate +channel
A -modulate 120
A -modulate 100,50
A -modulate 100,150,120
A -modulate 80,120,60
A -brightness-contrast 20x10
A -brightness-contrast -10x-30
A -level 10%,90%
A -level 10%,80%,1.5
A -level 20%
A +level 20%,70%
A +level-colors navy,lemonchiffon
A -level-colors black,gray80
A -gamma 2.2
A -gamma 0.45
A -gamma 1.2,0.9,1.5
A -auto-level
A -auto-gamma
A -normalize
A -contrast-stretch 2%x5%
A -contrast-stretch 0
A -linear-stretch 2%x3%
A -contrast
A +contrast
A -sigmoidal-contrast 5x50%
A +sigmoidal-contrast 5x50%
A -equalize
A -threshold 50%
A -channel G -threshold 40%
A -black-threshold 30%
A -white-threshold 70%
A -posterize 4
A -solarize 60%
A -sepia-tone 80%
A -fill orange -tint 60
A -fill blue -colorize 40
A -fill red -colorize 10,50,90
L -fill lime -opaque red
L -fuzz 20% -fill lime -opaque red
L -fuzz 20% -fill lime +opaque red
L -transparent white
L -fuzz 10% -transparent white
L -fuzz 5% -fill cyan -floodfill +2+2 white
A -evaluate add 20%
A -evaluate subtract 10%
A -evaluate multiply 1.5
A -evaluate divide 2
A -evaluate pow 1.7
A -evaluate log 5
A -evaluate max 50%
A -evaluate min 40%
A -evaluate set 30%
A -evaluate and 40000
A -evaluate sine 2
A -function polynomial 2,-1,0.2
A -function sinusoid 3,90
A -color-matrix '0.393 0.769 0.189 0.349 0.686 0.168 0.272 0.534 0.131'
A -color-matrix '1.2 0 0 0 0.9 0.1 0 0 1'
A -clamp
A -channel R -separate
A -separate -append
A -separate -combine
A -separate -swap 0,2 -combine
A ( -size 1x256 gradient:red-blue ) -clut
G ( -size 256x1 gradient:navy-yellow ) -clut
A -monochrome
A -colors 256 -colorspace gray
A -colors 16
A +dither -colors 8
L -unique-colors
A -ordered-dither o4x4
A -ordered-dither o8x8,4
A -type Grayscale
A -type Bilevel
A -alpha off
T -alpha off
T -alpha remove
T -background red -alpha remove
T -background red -alpha remove -alpha off
T -alpha extract
T -alpha set
T -alpha on -channel A -evaluate multiply 0.5 +channel
A -alpha set -channel A -evaluate set 40% +channel
A -alpha copy
A -background red -alpha shape
T -background red -flatten
T -channel A -separate
# neighbourhoods
A -blur 0x1
A -blur 0x3
A -blur 0x12
A -blur 5x2
T -blur 0x2
G -blur 0x2
A -channel R -blur 0x4 +channel
A -gaussian-blur 0x2
A -gaussian-blur 3x1.5
A -sharpen 0x1
A -sharpen 0x2
A -unsharp 0x1
A -unsharp 0x0.75+0.75+0.008
A -unsharp 1.5x1+0.7+0.02
T -unsharp 0x1
A -adaptive-sharpen 0x1
A -edge 1
A -edge 2
A -charcoal 1
A -emboss 0x1
A -median 1
A -statistic Median 5x5
A -statistic Minimum 3x3
A -statistic Maximum 3x3
A -statistic Mean 3x3
A -statistic StandardDeviation 3x3
A -morphology Erode Disk:2
A -morphology Dilate Square:1
A -morphology Open Diamond:2
A -morphology Close Octagon:3
A -morphology EdgeOut Disk:2
A -morphology Edge Square
A -morphology TopHat Disk:3
A -morphology Convolve '3x3: 0,-1,0 -1,5,-1 0,-1,0'
A -convolve '1,2,1,2,4,2,1,2,1'
A -define convolve:scale='!' -morphology Convolve Laplacian:0
A -motion-blur 0x8+45
A -motion-blur 0x5+0
A -vignette 0x10
T -background black -shadow 60x4+5+5 +repage
A ( +clone -background black -shadow 80x3+5+5 ) +swap -background white -layers merge +repage
A -raise 8x5
hald:4
A ( hald:4 -negate ) -hald-clut
A +raise 6
G -lat 15x15+5%
A -lat 9x9-2%
# several images
A B -append
A B +append
A B -gravity center -append
A B -background green -gravity south +append
A B -composite
A B -gravity center -composite
A B -geometry +20+10 -composite
A B -gravity southeast -geometry 30x30+5+5 -composite
A T -gravity center -composite
T B -gravity center -compose DstOver -composite
A B M -composite
A B -compose Multiply -composite
A B -compose Screen -composite
A B -compose Overlay -composite
A B -compose HardLight -composite
A B -compose SoftLight -composite
A B -compose Darken -composite
A B -compose Lighten -composite
A B -compose Difference -composite
A B -compose Exclusion -composite
A B -compose ColorDodge -composite
A B -compose ColorBurn -composite
A B -compose LinearBurn -composite
A B -compose LinearDodge -composite
A B -compose LinearLight -composite
A B -compose VividLight -composite
A B -compose PinLight -composite
A B -compose HardMix -composite
A B -compose Plus -composite
A B -compose MinusSrc -composite
A B -compose MinusDst -composite
A B -compose DivideSrc -composite
A B -compose DivideDst -composite
A B -compose Hue -composite
A B -compose Saturate -composite
A B -compose Luminize -composite
A B -compose Colorize -composite
A B -compose CopyRed -composite
A B -compose Copy -composite
A T -compose Multiply -composite
A T -compose Screen -composite
A T -compose Overlay -composite
A T -compose Difference -composite
T T -compose Xor -composite
A T -compose Atop -composite
A T -compose In -composite
A T -compose Out -composite
A T -compose DstIn -composite
A T -compose DstOut -composite
A T -compose DstAtop -composite
A T -compose Src -composite
A T -compose Clear -composite
A M -alpha off -compose CopyAlpha -composite
A M -alpha off -compose CopyOpacity -composite -background red -flatten
A B -compose Dissolve -define compose:args=30 -composite
A B -compose Blend -define compose:args=30 -composite
A B -compose Blend -define compose:args=30x90 -composite
A B -compose Mathematics -define compose:args=1,0,0,0 -composite
A B -compose Modulate -define compose:args=60 -composite
A ( B -resize 60x60! ) -gravity north -composite
A ( +clone -flip ) -append
A ( -clone 0 -blur 0x3 ) ( -clone 0 -negate ) -delete 0 +append
A B +swap -append
A B -reverse +append
A B -delete 0
A +duplicate -append
A B -insert 0 -append
A B -evaluate-sequence mean
A ( +clone -negate ) -evaluate-sequence max
A ( +clone -flop ) -evaluate-sequence mean
A B -layers merge
A B -mosaic
A B -flatten
T ( +clone -flop ) -background white -layers flatten
A -write mpr:x +delete mpr:x mpr:x +append
# made images
-size 80x60 xc:red
-size 80x60 xc:none
-size 80x60 'xc:rgba(10,200,30,0.5)'
-size 80x60 xc:#12345678
-size 80x60 'xc:hsl(120,50%,40%)'
-size 80x60 xc:gray33
-size 80x60 canvas:SteelBlue
-size 80x60 gradient:
-size 80x60 gradient:red-blue
-size 80x60 'gradient:rgba(255,0,0,0)-blue'
-size 80x60 -define gradient:angle=90 gradient:black-white
-size 80x60 radial-gradient:yellow-green
-size 90x60 pattern:checkerboard
# drawing
A -fill red -draw 'rectangle 10,10 60,40'
A -fill none -stroke blue -strokewidth 3 -draw 'rectangle 10,10 60,40'
A -fill yellow -stroke black -strokewidth 2 -draw 'circle 60,50 60,20'
A -fill 'rgba(0,255,0,0.4)' -draw 'circle 60,50 80,50'
A -stroke red -strokewidth 2 -draw 'line 5,5 110,90'
A -stroke red -draw 'line 5,20 110,20'
A -fill purple -draw 'polygon 20,20 90,30 60,80'
A -fill none -stroke white -strokewidth 4 -draw 'polyline 20,20 90,30 60,80'
A -fill cyan -draw 'ellipse 60,50 40,20 0,360'
A -fill none -stroke red -strokewidth 3 -draw 'arc 10,10 100,80 0,200'
A -fill orange -draw 'roundrectangle 10,10 100,80 15,15'
A -fill none -stroke black -strokewidth 2 -draw 'bezier 10,90 30,10 80,10 110,90'
A -fill blue -draw 'path "M 20,20 L 90,30 Q 100,80 50,90 C 30,80 10,60 20,20 Z"'
A -fill white -draw 'translate 60,50 rotate 30 rectangle -20,-10 20,10'
A -fill red -draw 'point 10,10'
A -fill white -stroke none -draw 'fill-opacity 0.5 rectangle 20,20 100,80'
A -fill red -stroke green -strokewidth 6 -draw 'stroke-linejoin round polygon 30,30 90,30 60,80'
A -fill none -stroke red -strokewidth 3 -draw 'stroke-dasharray 8 4 line 5,50 115,50'
# expressions
A -fx 'u*0.5'
A -fx 'u.r'
A -fx '(r+g+b)/3'
A -channel R -fx 'g' +channel
A -fx 'i/w'
A -fx 'hypot(i-w/2,j-h/2)<30?u:1-u'
A B -fx '(u+v)/2'
A -fx 'u.p{w-i-1,j}'
A -fx 'sin(i/10)*0.5+0.5'
A -fx 'u^2 > 0.25 ? 1 : 0'
A -fx 'xx=i/w; yy=j/h; xx*yy'
A -fx 'u-mean'
A -fx 'intensity'
A -sparse-color Voronoi '10,10 red 100,20 blue 60,80 lime'
A -sparse-color Shepards '10,10 red 100,20 blue 60,80 lime'
# filter choice after class and alpha changes
A ( -size 20x20 xc:red ) -composite -resize 90x70!
P.png ( -size 20x20 xc:red ) -composite -resize 90x70!
P.gif ( -size 20x20 xc:red ) -composite -resize 90x70!
A -channel R -separate +channel -resize 90x70!
P.png -channel R -separate +channel -resize 90x70!
P.gif -channel R -separate +channel -resize 90x70!
G -channel R -separate +channel -resize 90x70!
A -draw 'point 3,3' -resize 90x70!
P.png -draw 'point 3,3' -resize 90x70!
P.gif -draw 'point 3,3' -resize 90x70!
G -draw 'point 3,3' -resize 90x70!
A -background white -flatten -resize 90x70!
P.png -background white -flatten -resize 90x70!
P.gif -background white -flatten -resize 90x70!
G -background white -flatten -resize 90x70!
A -layers merge -resize 90x70!
P.png -layers merge -resize 90x70!
P.gif -layers merge -resize 90x70!
G -layers merge -resize 90x70!
A -draw 'point 3,3' -alpha off -resize 90x70!
P.png -draw 'point 3,3' -alpha off -resize 90x70!
P.gif -draw 'point 3,3' -alpha off -resize 90x70!
G -draw 'point 3,3' -alpha off -resize 90x70!
A -draw 'point 3,3' -type TrueColor -resize 90x70!
P.png -draw 'point 3,3' -type TrueColor -resize 90x70!
P.gif -draw 'point 3,3' -type TrueColor -resize 90x70!
G -draw 'point 3,3' -type TrueColor -resize 90x70!
A -draw 'point 3,3' -blur 0x1 -resize 90x70!
P.png -draw 'point 3,3' -blur 0x1 -resize 90x70!
P.gif -draw 'point 3,3' -blur 0x1 -resize 90x70!
G -draw 'point 3,3' -blur 0x1 -resize 90x70!
# HDRI clamping: operators that clamp vs keep out-of-range values
A -level 10%,90% -resize 90x70!
A -level 10%,90% -blur 0x2
A -level 10%,90%,1.5 -resize 90x70!
A -level 10%,90%,1.5 -blur 0x2
A +level -20%,120% -resize 90x70!
A -level-colors gray20,gray80 -resize 90x70!
A -level-colors gray20,gray80 -blur 0x2
A -linear-stretch 2%x2% -resize 90x70!
A -linear-stretch 2%x2% -blur 0x2
A -brightness-contrast 10x20 -resize 90x70!
A -brightness-contrast 10x20 -blur 0x2
A -sharpen 0x1 -resize 90x70!
A -sharpen 0x1 -blur 0x2
A -unsharp 0x1 -resize 90x70!
A -unsharp 0x1 -blur 0x2
A -function polynomial 1.5,0 -resize 90x70!
A -function polynomial 1.5,0 -blur 0x2
A -color-matrix 1.5,0,0,0,1.5,0,0,0,1.5 -resize 90x70!
A -color-matrix 1.5,0,0,0,1.5,0,0,0,1.5 -blur 0x2
A -edge 1 -resize 90x70!
A -edge 1 -blur 0x2
A -rotate 10 +repage -resize 90x70!
A -rotate 10 -blur 0x2
A -distort SRT 10 -resize 90x70!
A -distort SRT 10 -blur 0x2
A -charcoal 1
A -shear 5x0
# follow-on operators after out-of-range values
A -edge 1 -modulate 110,120
A -edge 1 -colorspace Gray
A -edge 1 -auto-level
A -edge 1 -evaluate multiply 0.5
A -edge 1 -posterize 4
A -edge 1 -scale 50%
A -brightness-contrast 10x20 -modulate 110,120
A -brightness-contrast 10x20 -colorspace Gray
A -brightness-contrast 10x20 -auto-level
A -brightness-contrast 10x20 -evaluate multiply 0.5
A -brightness-contrast 10x20 -posterize 4
A -brightness-contrast 10x20 -scale 50%
# blends with out-of-range inputs (alone and followed by resize)
A -edge 1 ( +clone -flop ) -compose Over -composite
A -edge 1 ( +clone -flop ) -compose Over -composite -resize 90x70!
A -edge 1 ( +clone -flop ) -compose Multiply -composite
A -edge 1 ( +clone -flop ) -compose Multiply -composite -resize 90x70!
A -edge 1 ( +clone -flop ) -compose Screen -composite
A -edge 1 ( +clone -flop ) -compose Screen -composite -resize 90x70!
A -edge 1 ( +clone -flop ) -compose Overlay -composite
A -edge 1 ( +clone -flop ) -compose Overlay -composite -resize 90x70!
A -edge 1 ( +clone -flop ) -compose Darken -composite
A -edge 1 ( +clone -flop ) -compose Darken -composite -resize 90x70!
A -edge 1 ( +clone -flop ) -compose Lighten -composite
A -edge 1 ( +clone -flop ) -compose Lighten -composite -resize 90x70!
A -edge 1 ( +clone -flop ) -compose Plus -composite
A -edge 1 ( +clone -flop ) -compose Plus -composite -resize 90x70!
A -edge 1 ( +clone -flop ) -compose Difference -composite
A -edge 1 ( +clone -flop ) -compose Difference -composite -resize 90x70!
A -edge 1 ( +clone -flop ) -compose Exclusion -composite
A -edge 1 ( +clone -flop ) -compose Exclusion -composite -resize 90x70!
A -edge 1 ( +clone -flop ) -compose Hard-Light -composite
A -edge 1 ( +clone -flop ) -compose Hard-Light -composite -resize 90x70!
A -edge 1 ( +clone -flop ) -compose Soft-Light -composite
A -edge 1 ( +clone -flop ) -compose Soft-Light -composite -resize 90x70!
A -edge 1 ( +clone -flop ) -compose Linear-Light -composite
A -edge 1 ( +clone -flop ) -compose Linear-Light -composite -resize 90x70!
A -edge 1 ( +clone -flop ) -compose Linear-Burn -composite
A -edge 1 ( +clone -flop ) -compose Linear-Burn -composite -resize 90x70!
A -edge 1 ( +clone -flop ) -compose Minus-Src -composite
A -edge 1 ( +clone -flop ) -compose Minus-Src -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Over -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Over -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Multiply -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Multiply -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Screen -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Screen -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Overlay -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Overlay -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Darken -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Darken -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Lighten -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Lighten -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Plus -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Plus -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Difference -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Difference -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Exclusion -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Exclusion -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Hard-Light -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Hard-Light -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Soft-Light -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Soft-Light -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Linear-Light -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Linear-Light -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Linear-Burn -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Linear-Burn -composite -resize 90x70!
A -brightness-contrast 10x20 ( +clone -flop ) -compose Minus-Src -composite
A -brightness-contrast 10x20 ( +clone -flop ) -compose Minus-Src -composite -resize 90x70!
# palette, gray and alpha inputs with HDRI clamping
P.png -brightness-contrast 10x20 -resize 90x70!
P.png -level 10%,90% -resize 90x70!
P.png -edge 1 -resize 90x70!
G -brightness-contrast 10x20 -resize 90x70!
G -level 10%,90% -resize 90x70!
G -edge 1 -resize 90x70!
T -brightness-contrast 10x20 -resize 90x70!
T -level 10%,90% -resize 90x70!
T -sharpen 0x1 -resize 90x70!
A ( +clone -edge 1 ) -compose Copy -composite -resize 90x70!
A -brightness-contrast 10x20 ( -size 120x100 xc:rgba(128,128,128,0.5) ) -compose Difference -composite
# staged -thumbnail and LanczosSharp across factors, modes and alpha
A -thumbnail 80x60!
A -thumbnail 40x30!
A -thumbnail 20x16!
A -thumbnail 200x160!
A -filter LanczosSharp -resize 40x30!
G -thumbnail 20x16!
P.png -thumbnail 20x16!
T -thumbnail 20x16!
"""


# Differences on purpose: where ImageMagick's result looks like a mistake, or has no fixed meaning.
KNOWN = {
    "A T -compose Src -composite": "outside the overlay ImageMagick smears the overlay's edge pixels; here it is empty",
    "A -shear 20x0": "resampled by the same filter as -distort, so edges are a little sharper",
    "A -transverse": "ImageMagick leaves the canvas with an offset of +20-20",
}


def read_pam(path):
    with open(path, "rb") as f:
        d = f.read()
    head, body = d.split(b"ENDHDR\n", 1)
    h = dict(l.split(b" ", 1) for l in head.split(b"\n")[1:] if b" " in l)
    w, hh, ch, top = (int(h[k]) for k in (b"WIDTH", b"HEIGHT", b"DEPTH", b"MAXVAL"))
    n = w * hh * ch
    v = struct.unpack(f">{n}H", body[: n * 2]) if top > 255 else [b * 257 for b in body[:n]]
    return w, hh, ch, v


def to_rgba(w, h, ch, v):
    """Everything as RGBA, with hidden colours ignored where fully transparent."""
    out = []
    for i in range(0, w * h * ch, ch):
        p = v[i: i + ch]
        r, g, b = (p[0], p[0], p[0]) if ch < 3 else p[:3]
        a = p[-1] if ch in (2, 4) else 65535
        out += (r * a // 65535, g * a // 65535, b * a // 65535, a)
    return out


def png(path, w, h, ch, rows):
    kind = {1: 0, 2: 4, 3: 2, 4: 6}[ch]
    raw = b"".join(b"\0" + bytes(r) for r in rows)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, kind, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def make_inputs(d):
    def photo(w, h, k):
        rows = []
        for y in range(h):
            r = []
            for x in range(w):
                t = math.sin(x / (7.0 + k)) * math.cos(y / (9.0 - k))
                e = 40 if (x // 17 + y // 13) % 2 else 0
                r += [max(0, min(255, int(v))) for v in (120 + 90 * t + e, 60 + x * 150 / w + e * 0.5, 200 - y * 170 / h - 30 * t)]
            rows.append(r)
        return rows
    png(d + "/A.png", 120, 100, 3, photo(120, 100, 0))
    png(d + "/B.png", 90, 80, 3, photo(90, 80, 3))
    png(d + "/G.png", 110, 90, 1, [[(x * 2 + y * y // 40 + 25 * ((x // 9) % 2)) % 256 for x in range(110)] for y in range(90)])
    t = []
    for y, row in enumerate(photo(100, 80, 1)):
        r = []
        for x in range(100):
            q = math.hypot(x - 50, y - 40)
            r += row[x * 3: x * 3 + 3] + [max(0, min(255, int((46 - q) * 12)))]
        t.append(r)
    png(d + "/T.png", 100, 80, 4, t)
    logo = []
    for y in range(80):
        r = []
        for x in range(110):
            c = (255, 255, 255)
            if 20 <= x < 80 and 15 <= y < 60:
                c = (255, 0, 0)
            if math.hypot(x - 60, y - 40) < 14:
                c = (0, 60, 200)
            if 25 <= x < 40 and 45 <= y < 55:
                c = (240, 20, 10)
            r += c
        logo.append(r)
    png(d + "/L.png", 110, 80, 3, logo)
    png(d + "/M.png", 120, 100, 1, [[min(255, max(0, int(300 - 5 * math.hypot(x - 60, y - 50)))) for x in range(120)] for y in range(100)])


def make_extra_inputs(d, ref):
    subprocess.run([ref, "A.png", "-colors", "32", "P.gif"], cwd=d, check=True)
    subprocess.run([ref, "A.png", "-colors", "32", "PNG8:P.png"], cwd=d, check=True)
    subprocess.run([ref, "A.png", "-colors", "32", "-type", "palette", "BMP3:P.bmp"], cwd=d, check=True)
    subprocess.run([ref, "A.png", "-colors", "32", "-type", "palette", "P.tif"], cwd=d, check=True)
    subprocess.run([ref, "G.png", "-quality", "90", "G.jpg"], cwd=d, check=True)
    subprocess.run([ref, "G.png", "-depth", "16", "G16.png"], cwd=d, check=True)
    subprocess.run([ref, "P.gif", "P.gif", "anim.gif"], cwd=d, check=True)


def soften(w, h, ch, v):
    """A 9x9 box blur, so that dither patterns become the tone they stand for."""
    v = [float(x) for x in v]
    for step, count, lines in ((1, w, h), (w, h, w)):
        out = [0.0] * len(v)
        for line in range(lines):
            base = line * (w if step == 1 else 1)
            for c in range(ch):
                at = [(base + i * step) * ch + c for i in range(count)]
                run = [0.0]
                for i in at:
                    run.append(run[-1] + v[i])
                for k, i in enumerate(at):
                    lo, hi = max(0, k - 4), min(count, k + 5)
                    out[i] = (run[hi] - run[lo]) / (hi - lo)
        v = out
    return w, h, ch, [int(x) for x in v]


def widen(w, h, ch, v):
    return w, h, 4, to_rgba(w, h, ch, v)


def grade(a, b, line="", source=None):
    if a is None or b is None:
        return ("exact", 0, 0.0) if a is b else ("FAR", 65535, 1.0)
    if a[:2] != b[:2]:
        return "FAR", 65535, 1.0
    x, y = to_rgba(*a), to_rgba(*b)
    worst = 0
    total = 0
    for p, q in zip(x, y):
        d = abs(p - q)
        if d > worst:
            worst = d
        total += d * d
    rms = math.sqrt(total / max(1, len(x))) / 65535
    if rms >= 0.01 and re.search(r"-draw|-annotate|label:|caption:", line) and rms < 0.03:
        return "drawn", worst, rms
    if rms >= 0.01 and re.search(r"-colors|-monochrome|Bilevel|-posterize|-remap|-ordered-dither", line):
        plain = soften(*widen(*source))
        theirs = grade(soften(*widen(*a)), plain)[2]
        if grade(soften(*widen(*b)), plain)[2] <= theirs * 1.1:
            return "mixed", worst, rms
    return ("exact" if worst <= 1 else "equal" if worst <= 258 else "close" if rms < 0.01 else "FAR"), worst, rms


def canvas(run):
    """The page of each image. An unset one, or one too small for the picture, means the picture's size."""
    pages = run[1].split()
    if run[0] and len(pages) == 1:
        w, h, x, y = re.match(r"(\d+)x(\d+)([-+]\d+)([-+]\d+)", pages[0]).groups()
        if x == y == "+0" and (int(w) < run[0][0] or int(h) < run[0][1]):
            return [f"{run[0][0]}x{run[0][1]}+0+0"]
    return pages


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--reference", required=True)
    p.add_argument("--bloodmagick", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--json")
    p.add_argument("--all", action="store_true", help="list every command, not just the inexact ones")
    p.add_argument("--keep", help="keep the pictures of commands that differ in this folder")
    a = p.parse_args()
    ref, ours = os.path.abspath(a.reference), os.path.abspath(a.bloodmagick)
    counts, rows = collections.Counter(), []
    with tempfile.TemporaryDirectory() as d:
        make_inputs(d)
        make_extra_inputs(d, ref)
        for n, line in enumerate(l for l in COMMANDS.splitlines() if l and not l.startswith("#")):
            if a.only not in line:
                continue
            args = [w + ".png" if w in "ABGTLM" and len(w) == 1 else w for w in shlex.split(line)]
            got = []
            source = None
            if re.search(r"-colors|-monochrome|Bilevel|-posterize|-remap|-ordered-dither", line):
                subprocess.run([ref, args[0], "-depth", "16", f"{d}/src.pam"], cwd=d)
                source = read_pam(f"{d}/src.pam")
            for who, prog in (("ref", ref), ("our", ours)):
                out = f"{d}/{who}.pam"
                for f in (out, out + ".txt"):
                    if os.path.exists(f):
                        os.remove(f)
                r = subprocess.run([prog, *args, "-format", "%g\n", "-write", f"info:{out}.txt", "-depth", "16", "+adjoin", out],
                                   cwd=d, capture_output=True, text=True, timeout=120)
                if not os.path.exists(out) and os.path.exists(f"{d}/{who}-0.pam"):
                    os.rename(f"{d}/{who}-0.pam", out)
                img = read_pam(out) if os.path.exists(out) else None
                page = open(out + ".txt").read() if os.path.exists(out + ".txt") else ""
                got.append((img, page, r.returncode, r.stderr.strip()))
            g, worst, rms = grade(got[0][0], got[1][0], line, source)
            note = ""
            if (got[0][2] == 0) != (got[1][2] == 0):
                g, note = "FAR", f"exit {got[0][2]} and {got[1][2]}: {(got[1][3] or got[0][3])[:110]}"
            elif got[0][0] and got[1][0] and got[0][0][:2] != got[1][0][:2]:
                note = f"size {got[0][0][0]}x{got[0][0][1]} and {got[1][0][0]}x{got[1][0][1]}"
            elif canvas(got[0]) != canvas(got[1]):
                g, note = "FAR", f"canvas {got[0][1].split()} and {got[1][1].split()}"
            if g == "FAR" and line in KNOWN:
                g, note = "known", KNOWN[line]
            counts[g] += 1
            rows.append({"command": line, "grade": g, "worst": worst, "rms": rms, "note": note})
            if a.keep and g == "FAR":
                os.makedirs(a.keep, exist_ok=True)
                for who in ("ref", "our"):
                    if os.path.exists(f"{d}/{who}.pam"):
                        os.replace(f"{d}/{who}.pam", f"{a.keep}/{n}-{who}.pam")
    for r in sorted(rows, key=lambda r: ("FAR known mixed drawn close equal exact".split().index(r["grade"]), -r["rms"])):
        if a.all or r["grade"] in ("FAR", "known", "close", "drawn", "mixed"):
            print(f"{r['grade']:5} {r['worst'] / 257:6.1f} {r['rms'] * 100:6.2f}%  {r['command']}   {r['note']}")
    total = sum(counts.values())
    print(f"\n{total} commands: {counts['exact']} exact, {counts['equal']} equal, {counts['close']} close, "
          f"{counts['drawn']} drawn, {counts['mixed']} mixed, {counts['known']} known, {counts['FAR']} far")
    if a.json:
        version = subprocess.run([ref, "-version"], capture_output=True, text=True).stdout.splitlines()[0]
        with open(a.json, "w") as f:
            json.dump({"reference": version, "counts": counts, "commands": rows}, f, indent=1)
    return 1 if counts["FAR"] else 0


if __name__ == "__main__":
    sys.exit(main())
