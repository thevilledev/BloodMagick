# SVG rendering differences

This review covers the pinned resvg suite at `d8e0643`, using its own fonts, a transparent background and reference dimensions. Each row is an output that exceeded the 2% RMSE threshold with exit status zero. These cases still count as failures. The list is for review and is never read by the renderer or the comparison test.

The notes identify the affected behaviour and current implementation limits. They do not establish that every reference is normative, especially for invalid SVG. A maintainer still needs to decide which differences are acceptable.

## filters (11)

| File | RMSE | Review note |
| --- | ---: | --- |
| `feColorMatrix/type=saturate-with-a-large-coefficient.svg` | 60.152% | Out-of-range saturation coefficients are applied directly. |
| `feColorMatrix/type=saturate-with-negative-coefficient.svg` | 42.936% | Out-of-range saturation coefficients are applied directly. |
| `feFlood/with-opacity-on-target-element.svg` | 11.331% | Flood opacity and target opacity are applied in a different order. |
| `feGaussianBlur/complex-transform.svg` | 4.845% | The kernel is aligned to the device axes under a compound transform. |
| `feOffset/complex-transform.svg` | 9.096% | Device offsets round to whole pixels after viewport and transform resolution. |
| `feOffset/percentage-values.svg` | 41.902% | Device offsets round to whole pixels after viewport and transform resolution. |
| `filter/default-color-interpolation-filters.svg` | 3.620% | The filter uses device-space bounds and premultiplied samples. Region clipping or colour interpolation differs. |
| `filter/on-the-root-svg.svg` | 43.867% | The filter uses device-space bounds and premultiplied samples. Region clipping or colour interpolation differs. |
| `filter/transform-on-shape-with-filter-region.svg` | 16.804% | The filter region is based on approximate glyph outline bounds. |
| `filter/with-region-and-filterUnits=userSpaceOnUse.svg` | 2.658% | The filter uses device-space bounds and premultiplied samples. Region clipping or colour interpolation differs. |
| `filter/with-region.svg` | 4.407% | The filter uses device-space bounds and premultiplied samples. Region clipping or colour interpolation differs. |

## paint-servers (21)

| File | RMSE | Review note |
| --- | ---: | --- |
| `linearGradient/attributes-via-xlink-href-from-radialGradient.svg` | 15.052% | Gradient inheritance and fallback differ for cross-type templates, invalid transforms and reference cycles. |
| `linearGradient/invalid-gradientTransform.svg` | 41.309% | Gradient inheritance and fallback differ for cross-type templates, invalid transforms and reference cycles. |
| `linearGradient/recursive-xlink-href-3.svg` | 65.320% | Gradient inheritance and fallback differ for cross-type templates, invalid transforms and reference cycles. |
| `pattern/invalid-patternTransform.svg` | 18.261% | Invalid pattern transforms are interpreted as identity. |
| `pattern/out-of-order-referencing.svg` | 7.272% | Pattern tiles use integer surface extents and nearest sampling, with clipping at tile boundaries. |
| `pattern/overflow=visible.svg` | 34.843% | Pattern tiles use integer surface extents and nearest sampling, with clipping at tile boundaries. |
| `pattern/pattern-on-child.svg` | 3.026% | Pattern tiles use integer surface extents and nearest sampling, with clipping at tile boundaries. |
| `pattern/patternContentUnits=objectBoundingBox.svg` | 2.399% | Pattern tiles use integer surface extents and nearest sampling, with clipping at tile boundaries. |
| `pattern/patternUnits=userSpaceOnUse-with-percent.svg` | 5.423% | Pattern tiles use integer surface extents and nearest sampling, with clipping at tile boundaries. |
| `pattern/text-child.svg` | 4.719% | Pattern tiles use integer surface extents and nearest sampling, with clipping at tile boundaries. |
| `pattern/transform-and-patternTransform.svg` | 2.647% | Pattern tiles use integer surface extents and nearest sampling, with clipping at tile boundaries. |
| `pattern/with-patternTransform.svg` | 3.602% | Pattern tiles use integer surface extents and nearest sampling, with clipping at tile boundaries. |
| `pattern/with-x-and-y.svg` | 4.279% | Pattern tiles use integer surface extents and nearest sampling, with clipping at tile boundaries. |
| `radialGradient/fr=-1.svg` | 17.073% | Invalid or degenerate gradient geometry has different fallback behaviour. |
| `radialGradient/fr=0.5.svg` | 78.123% | Invalid or degenerate gradient geometry has different fallback behaviour. |
| `radialGradient/invalid-gradientTransform.svg` | 41.309% | Invalid or degenerate gradient geometry has different fallback behaviour. |
| `radialGradient/invalid-gradientUnits.svg` | 43.949% | Invalid or degenerate gradient geometry has different fallback behaviour. |
| `radialGradient/negative-r.svg` | 17.073% | Invalid or degenerate gradient geometry has different fallback behaviour. |
| `stop/invalid-offset-1.svg` | 25.703% | Invalid offsets and sharp transitions are quantized by the 256-entry gradient table. |
| `stop/invalid-offset-2.svg` | 12.911% | Invalid offsets and sharp transitions are quantized by the 256-entry gradient table. |
| `stop/stops-with-equal-offset-3.svg` | 2.234% | Invalid offsets and sharp transitions are quantized by the 256-entry gradient table. |

## painting (23)

| File | RMSE | Review note |
| --- | ---: | --- |
| `fill/radial-gradient-on-text.svg` | 2.950% | The gradient uses the text outline bounds. |
| `fill/rgb-int-int-int.svg` | 41.309% | RGB parsing and the fill bounds on text differ from the reference. |
| `fill/rgba-0-50percent-0-0.5.svg` | 28.173% | RGB parsing and the fill bounds on text differ from the reference. |
| `image-rendering/optimizeSpeed-on-SVG.svg` | 8.824% | The renderer uses bilinear image sampling regardless of the quality hint. |
| `image-rendering/optimizeSpeed.svg` | 8.558% | The renderer uses bilinear image sampling regardless of the quality hint. |
| `isolation/as-property.svg` | 15.958% | Isolation via a presentation attribute is applied as a CSS property. |
| `marker/default-clip.svg` | 2.178% | Marker orientation, clipping and vertex placement differ at subpaths and viewport edges. |
| `marker/on-ArcTo.svg` | 2.844% | Marker orientation, clipping and vertex placement differ at subpaths and viewport edges. |
| `marker/target-with-subpaths-2.svg` | 21.804% | Marker orientation, clipping and vertex placement differ at subpaths and viewport edges. |
| `marker/the-marker-property.svg` | 6.267% | Marker orientation, clipping and vertex placement differ at subpaths and viewport edges. |
| `marker/with-a-large-stroke.svg` | 2.178% | Marker orientation, clipping and vertex placement differ at subpaths and viewport edges. |
| `marker/with-invalid-markerUnits.svg` | 2.178% | Marker orientation, clipping and vertex placement differ at subpaths and viewport edges. |
| `marker/with-markerUnits=userSpaceOnUse.svg` | 2.178% | Marker orientation, clipping and vertex placement differ at subpaths and viewport edges. |
| `marker/with-viewBox-1.svg` | 24.427% | Marker orientation, clipping and vertex placement differ at subpaths and viewport edges. |
| `mix-blend-mode/as-property.svg` | 15.957% | The presentation attribute is applied as a CSS blend mode. |
| `overflow/auto-on-marker.svg` | 12.928% | Marker viewports default to clipping and have limited overflow inheritance. |
| `overflow/inherit-on-marker-without-parent.svg` | 12.928% | Marker viewports default to clipping and have limited overflow inheritance. |
| `overflow/inherit-on-marker.svg` | 12.928% | Marker viewports default to clipping and have limited overflow inheritance. |
| `paint-order/on-text.svg` | 2.442% | Text spans are painted separately with their own stroke order. |
| `paint-order/on-tspan.svg` | 6.997% | Text spans are painted separately with their own stroke order. |
| `stroke-linejoin/arcs.svg` | 19.001% | The arcs join is not implemented. |
| `stroke-width/negative.svg` | 18.225% | The renderer ignores negative stroke widths. |
| `stroke/pattern-with-objectBoundingBox-fallback-on-zero-bbox-shape.svg` | 8.408% | The fallback for a pattern on a zero-area bounding box is incomplete. |

## shapes (4)

| File | RMSE | Review note |
| --- | ---: | --- |
| `rect/ch-values.svg` | 46.035% | The width of a zero glyph is not available during shape layout. |
| `rect/vmin-and-vmax-values.svg` | 41.481% | Viewport units use the SVG user viewport rather than the output surface. |
| `rect/vw-and-vh-values.svg` | 41.481% | Viewport units use the SVG user viewport rather than the output surface. |
| `rect/with-child.svg` | 44.757% | Character-based units, viewport sizing and children of shape elements differ. |

## structure (25)

| File | RMSE | Review note |
| --- | ---: | --- |
| `defs/style-inheritance-on-text.svg` | 10.822% | Text planning does not inherit font properties from a referencing use element. |
| `image/embedded-svg-without-mime.svg` | 6.735% | The embedded SVG is sampled from an intrinsic-size bitmap before the outer transform. |
| `image/embedded-svg.svg` | 6.735% | The embedded SVG is sampled from an intrinsic-size bitmap before the outer transform. |
| `image/external-svg-with-transform.svg` | 7.553% | The embedded SVG is sampled from an intrinsic-size bitmap before the outer transform. |
| `image/preserveAspectRatio=none-on-svg.svg` | 7.704% | The embedded SVG is sampled from an intrinsic-size bitmap before the outer transform. |
| `image/preserveAspectRatio=xMaxYMax-meet-on-svg.svg` | 7.571% | The embedded SVG is sampled from an intrinsic-size bitmap before the outer transform. |
| `image/preserveAspectRatio=xMaxYMax-slice-on-svg.svg` | 10.919% | The embedded SVG is sampled from an intrinsic-size bitmap before the outer transform. |
| `image/preserveAspectRatio=xMidYMid-meet-on-svg.svg` | 7.600% | The embedded SVG is sampled from an intrinsic-size bitmap before the outer transform. |
| `image/preserveAspectRatio=xMidYMid-slice-on-svg.svg` | 9.089% | The embedded SVG is sampled from an intrinsic-size bitmap before the outer transform. |
| `image/preserveAspectRatio=xMinYMin-meet-on-svg.svg` | 7.571% | The embedded SVG is sampled from an intrinsic-size bitmap before the outer transform. |
| `image/preserveAspectRatio=xMinYMin-slice-on-svg.svg` | 10.914% | The embedded SVG is sampled from an intrinsic-size bitmap before the outer transform. |
| `svg/funcIRI-parsing.svg` | 53.882% | The scanner accepts local names and invalid identifiers and sizes more broadly than the reference. |
| `svg/funcIRI-with-invalid-characters.svg` | 53.882% | The scanner accepts local names and invalid identifiers and sizes more broadly than the reference. |
| `svg/invalid-id-attribute-1.svg` | 41.309% | The scanner accepts local names and invalid identifiers and sizes more broadly than the reference. |
| `svg/invalid-id-attribute-2.svg` | 41.309% | The scanner accepts local names and invalid identifiers and sizes more broadly than the reference. |
| `svg/mixed-namespaces.svg` | 11.023% | The scanner accepts local names and invalid identifiers and sizes more broadly than the reference. |
| `svg/negative-size.svg` | 48.518% | The scanner accepts local names and invalid identifiers and sizes more broadly than the reference. |
| `svg/no-size.svg` | 32.605% | The scanner accepts local names and invalid identifiers and sizes more broadly than the reference. |
| `svg/rect-inside-a-non-SVG-element.svg` | 44.757% | The scanner accepts local names and invalid identifiers and sizes more broadly than the reference. |
| `svg/xmlns-validation.svg` | 44.757% | The scanner accepts local names and invalid identifiers and sizes more broadly than the reference. |
| `svg/zero-size.svg` | 48.518% | The scanner accepts local names and invalid identifiers and sizes more broadly than the reference. |
| `symbol/with-transform-on-use.svg` | 7.245% | The symbol viewport transform is composed differently at the use site. |
| `symbol/with-transform.svg` | 30.889% | The symbol viewport transform is composed differently at the use site. |
| `transform-origin/on-pattern-object-bounding-box.svg` | 38.926% | Object-space origins are resolved before pattern and text path sampling. |
| `transform-origin/on-text-path.svg` | 7.609% | Object-space origins are resolved before pattern and text path sampling. |

## text (96)

| File | RMSE | Review note |
| --- | ---: | --- |
| `alignment-baseline/baseline.svg` | 17.216% | The baseline is resolved from simple font metrics, including on curved text. |
| `alignment-baseline/middle-on-textPath.svg` | 2.380% | The baseline is resolved from simple font metrics, including on curved text. |
| `alignment-baseline/text-after-edge.svg` | 17.202% | The baseline is resolved from simple font metrics, including on curved text. |
| `alignment-baseline/two-textPath-with-middle-on-first.svg` | 3.440% | The baseline is resolved from simple font metrics, including on curved text. |
| `baseline-shift/inheritance-1.svg` | 17.636% | The root and nested span shifts accumulate differently. |
| `baseline-shift/inheritance-3.svg` | 12.544% | The root and nested span shifts accumulate differently. |
| `baseline-shift/inheritance-4.svg` | 12.479% | The root and nested span shifts accumulate differently. |
| `baseline-shift/inheritance-5.svg` | 12.479% | The root and nested span shifts accumulate differently. |
| `dominant-baseline/alignment-baseline=baseline-on-tspan.svg` | 3.040% | A span can reset its inherited alignment baseline. |
| `font-family/bold-sans-serif.svg` | 10.677% | Generic family mapping differs from the reference font selection. |
| `font-family/cursive.svg` | 10.337% | Generic family mapping differs from the reference font selection. |
| `font-family/fantasy.svg` | 10.605% | Generic family mapping differs from the reference font selection. |
| `font-family/monospace.svg` | 4.459% | Generic family mapping differs from the reference font selection. |
| `font-family/sans-serif.svg` | 7.040% | Generic family mapping differs from the reference font selection. |
| `font-family/serif.svg` | 9.735% | Generic family mapping differs from the reference font selection. |
| `font-kerning/arabic-script.svg` | 4.621% | GPOS contextual kerning in Arabic runs is unavailable. |
| `font-kerning/as-property.svg` | 6.328% | Kerning comes from horizontal pair adjustments and is not full contextual shaping. |
| `font-kerning/none.svg` | 2.039% | Kerning comes from horizontal pair adjustments and is not full contextual shaping. |
| `font-size/em-on-the-root-element.svg` | 11.690% | Named and root-relative font sizes differ from the reference sizing rules. |
| `font-size/ex-on-the-root-element.svg` | 9.662% | Named and root-relative font sizes differ from the reference sizing rules. |
| `font-size/named-value-without-a-parent.svg` | 7.379% | Named and root-relative font sizes differ from the reference sizing rules. |
| `font-size/named-value.svg` | 9.818% | Named and root-relative font sizes differ from the reference sizing rules. |
| `font-size/percent-value-without-a-parent.svg` | 11.741% | Named and root-relative font sizes differ from the reference sizing rules. |
| `font-stretch/narrower.svg` | 9.477% | No narrower face is synthesized when a matching width is absent. |
| `font-weight/bolder-with-clamping.svg` | 9.708% | Relative and unavailable weights use filename-based variant matching. |
| `font-weight/invalid-number-1.svg` | 10.703% | Relative and unavailable weights use filename-based variant matching. |
| `font-weight/lighter-with-clamping.svg` | 11.111% | Relative and unavailable weights use filename-based variant matching. |
| `font-weight/lighter-without-parent.svg` | 7.861% | Relative and unavailable weights use filename-based variant matching. |
| `lengthAdjust/spacingAndGlyphs.svg` | 2.185% | The length adjustment changes advances per glyph, including in decorated and curved runs. |
| `lengthAdjust/text-on-path.svg` | 2.493% | The length adjustment changes advances per glyph, including in decorated and curved runs. |
| `lengthAdjust/vertical.svg` | 15.269% | The glyph scale acts on the local x axis across vertical runs. |
| `lengthAdjust/with-underline.svg` | 7.036% | The length adjustment changes advances per glyph, including in decorated and curved runs. |
| `letter-spacing/filter-bbox.svg` | 15.451% | The filter region is based on approximate glyph outline bounds. |
| `letter-spacing/mixed-scripts.svg` | 7.330% | Visual ordering uses the whole chunk while letter spacing is applied per glyph. |
| `letter-spacing/non-ASCII-character.svg` | 6.408% | The spacing and filtered bounds use glyph advances instead of complete cluster bounds. |
| `letter-spacing/on-Arabic.svg` | 6.184% | Joining forms are selected before spacing. Contextual changes to the connected run are missing. |
| `text-anchor/coordinates-list.svg` | 98.280% | The reference uses an opaque white background. This run uses transparent pixels. Chunk anchoring restarts when an absolute coordinate is supplied. |
| `text-decoration/all-types-inline-comma-separated.svg` | 7.643% | Decoration geometry and colour are computed per glyph and span. |
| `text-decoration/all-types-inline-no-spaces.svg` | 7.643% | Decoration geometry and colour are computed per glyph and span. |
| `text-decoration/all-types-inline.svg` | 8.019% | Decoration geometry and colour are computed per glyph and span. |
| `text-decoration/indirect-with-multiple-colors.svg` | 5.612% | Decoration geometry and colour are computed per glyph and span. |
| `text-decoration/indirect.svg` | 4.742% | Decoration geometry and colour are computed per glyph and span. |
| `text-decoration/style-resolving-1.svg` | 4.798% | Decoration geometry and colour are computed per glyph and span. |
| `text-decoration/style-resolving-2.svg` | 4.798% | Decoration geometry and colour are computed per glyph and span. |
| `text-decoration/style-resolving-4.svg` | 11.786% | Decoration geometry and colour are computed per glyph and span. |
| `text-decoration/tspan-decoration.svg` | 2.443% | Decoration geometry and colour are computed per glyph and span. |
| `text-decoration/with-textLength-on-a-single-character.svg` | 3.379% | Decoration geometry and colour are computed per glyph and span. |
| `text/bidi-reordering.svg` | 7.138% | Implicit bidi ordering is applied, but Arabic contextual substitutions and positioning are incomplete. |
| `text/complex-graphemes-and-coordinates-list.svg` | 6.176% | Grapheme positioning, percentage coordinates and ink bounds differ. |
| `text/fill-rule=evenodd.svg` | 7.450% | The text now uses nonzero winding. Arabic contextual glyph positioning still differs. |
| `text/filter-bbox.svg` | 19.888% | The filter region is based on approximate glyph outline bounds. |
| `text/percent-value-on-dx-and-dy.svg` | 2.465% | Grapheme positioning, percentage coordinates and ink bounds differ. |
| `text/percent-value-on-x-and-y.svg` | 2.465% | Grapheme positioning, percentage coordinates and ink bounds differ. |
| `text/real-text-height.svg` | 3.095% | Grapheme positioning, percentage coordinates and ink bounds differ. |
| `textLength/arabic-with-lengthAdjust.svg` | 7.802% | The requested width is distributed over shaped advances without contextual Arabic positioning. |
| `textLength/arabic.svg` | 6.743% | Spacing adjustment acts on individual joining forms in the visual run. |
| `textLength/on-a-single-tspan.svg` | 3.495% | Nested target lengths are resolved separately using glyph advances. |
| `textLength/on-text-and-tspan.svg` | 17.573% | Nested target lengths are resolved separately using glyph advances. |
| `textPath/closed-path.svg` | 5.382% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/dy-with-tiny-coordinates.svg` | 7.596% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/m-A-path.svg` | 2.869% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/m-L-Z-path.svg` | 4.447% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/path-with-ClosePath.svg` | 4.977% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/path-with-subpaths.svg` | 2.121% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/simple-case.svg` | 5.061% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/spacing=auto.svg` | 5.061% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/startOffset=-100.svg` | 2.911% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/startOffset=10percent.svg` | 5.390% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/startOffset=30.svg` | 5.504% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/startOffset=5mm.svg` | 5.294% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/tspan-with-absolute-position.svg` | 3.035% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/tspan-with-relative-position.svg` | 4.248% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/two-paths.svg` | 7.153% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/with-baseline-shift-and-rotate.svg` | 19.133% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/with-baseline-shift.svg` | 5.048% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/with-big-letter-spacing.svg` | 6.519% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/with-coordinates-on-text.svg` | 5.312% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/with-coordinates-on-textPath.svg` | 5.058% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/with-filter.svg` | 2.580% | The filter region is based on approximate glyph outline bounds. |
| `textPath/with-invalid-path-and-xlink-href.svg` | 97.434% | The reference uses an opaque white background. This run uses transparent pixels. The inline SVG 2 path and the href have different precedence or support in the reference. |
| `textPath/with-letter-spacing.svg` | 5.452% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/with-path-and-xlink-href.svg` | 97.424% | The reference uses an opaque white background. This run uses transparent pixels. The inline SVG 2 path and the href have different precedence or support in the reference. |
| `textPath/with-path.svg` | 97.424% | The reference uses an opaque white background. This run uses transparent pixels. The inline SVG 2 path and the href have different precedence or support in the reference. |
| `textPath/with-rotate.svg` | 4.663% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/with-text-anchor.svg` | 3.597% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/with-transform-on-a-referenced-path.svg` | 5.047% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/with-transform-outside-a-referenced-path.svg` | 5.130% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `textPath/with-underline.svg` | 5.188% | Placement uses a flattened centreline and a tangent at each glyph midpoint. |
| `tspan/mixed-font-size.svg` | 9.189% | Shaping stops at span boundaries, changing metrics in mixed runs. |
| `tspan/text-shaping-across-multiple-tspan-2.svg` | 6.870% | Shaping stops at span boundaries, changing metrics in mixed runs. |
| `writing-mode/arabic-with-rl.svg` | 7.047% | Arabic contextual forms and positioning are incomplete even though the direction is resolved. |
| `writing-mode/horizontal-tb.svg` | 2.188% | Horizontal text metrics and glyph placement differ. |
| `writing-mode/japanese-with-tb.svg` | 11.357% | The vertical glyph origin uses vmtx and the TrueType glyph top. The reference baseline differs. |
| `writing-mode/tb-and-punctuation.svg` | 6.680% | Vertical punctuation uses vert substitutions with vmtx advances. Spacing and alignment differ. |
| `writing-mode/vertical-lr.svg` | 2.071% | Sideways Latin uses the typographic centre. Outline rasterization and baseline differ slightly. |
| `writing-mode/vertical-rl.svg` | 2.071% | Sideways Latin uses the typographic centre. Outline rasterization and baseline differ slightly. |
