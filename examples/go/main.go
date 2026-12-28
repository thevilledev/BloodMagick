package main

/*
#cgo CFLAGS: -I${SRCDIR}/../../include
#cgo linux LDFLAGS: -L${SRCDIR}/../../build -Wl,-rpath,${SRCDIR}/../../build -lbloodmagick -lm
#cgo darwin LDFLAGS: -L${SRCDIR}/../../build -Wl,-rpath,${SRCDIR}/../../build -lbloodmagick -lm
#include <stdlib.h>
#include "bloodmagick.h"
*/
import "C"

import (
	"fmt"
	"os"
	"unsafe"
)

// Error represents a non-OK status returned by libbloodmagick.
type Error struct {
	Status  int32
	Message string
}

func (e *Error) Error() string {
	return fmt.Sprintf("bloodmagick error (status %d): %s", e.Status, e.Message)
}

// takeBMString copies a BloodMagick-owned C string into a Go string and frees it.
func takeBMString(p *C.char) string {
	if p == nil {
		return ""
	}
	defer C.bm_string_free(p)
	return C.GoString(p)
}

// Version returns the static library version string (do not free).
func Version() string {
	return C.GoString(C.bm_version())
}

// Wand wraps an opaque BloodMagick bm_wand_t handle.
type Wand struct {
	handle C.bm_wand_t
}

func NewWand() (*Wand, error) {
	h := C.bm_new()
	if h == 0 {
		return nil, &Error{Status: C.BM_ERR_ALLOC, Message: "bm_new returned null handle"}
	}
	return &Wand{handle: h}, nil
}

func (w *Wand) Close() {
	if w.handle != 0 {
		C.bm_free(w.handle)
		w.handle = 0
	}
}

func (w *Wand) LastError() string {
	return takeBMString(C.bm_last_error_dup(w.handle))
}

func (w *Wand) ClearError() {
	C.bm_clear_error(w.handle)
}

func (w *Wand) check(status C.int32_t) error {
	if status == C.BM_OK {
		return nil
	}
	msg := w.LastError()
	if msg == "" {
		msg = "unknown error"
	}
	return &Error{Status: int32(status), Message: msg}
}

func (w *Wand) SetOption(opt, value string) error {
	cOpt := C.CString(opt)
	defer C.free(unsafe.Pointer(cOpt))
	cVal := C.CString(value)
	defer C.free(unsafe.Pointer(cVal))
	return w.check(C.bm_set_option(w.handle, cOpt, cVal))
}

func (w *Wand) LoadFile(path string) error {
	cPath := C.CString(path)
	defer C.free(unsafe.Pointer(cPath))
	return w.check(C.bm_load_file(w.handle, cPath))
}

func (w *Wand) LoadBytes(data []byte, formatHint string) error {
	var dataPtr *C.uint8_t
	if len(data) > 0 {
		dataPtr = (*C.uint8_t)(unsafe.Pointer(&data[0]))
	}
	var cHint *C.char
	if formatHint != "" {
		cHint = C.CString(formatHint)
		defer C.free(unsafe.Pointer(cHint))
	}
	return w.check(C.bm_load_bytes(w.handle, dataPtr, C.uint64_t(len(data)), cHint))
}

func (w *Wand) AutoOrient() error {
	return w.check(C.bm_auto_orient(w.handle))
}

func (w *Wand) Strip() error {
	return w.check(C.bm_strip(w.handle))
}

func (w *Wand) ResizeGeometry(geometry string) error {
	cGeom := C.CString(geometry)
	defer C.free(unsafe.Pointer(cGeom))
	return w.check(C.bm_resize_geometry(w.handle, cGeom))
}

func (w *Wand) SetQuality(quality uint64) error {
	return w.check(C.bm_set_quality(w.handle, C.uint64_t(quality)))
}

func (w *Wand) Exec(args ...string) error {
	if len(args) == 0 {
		return w.check(C.bm_wand_exec(w.handle, 0, nil))
	}
	ptrSize := unsafe.Sizeof((*C.char)(nil))
	argv := C.calloc(C.size_t(len(args)), C.size_t(ptrSize))
	if argv == nil {
		return &Error{Status: C.BM_ERR_ALLOC, Message: "failed to allocate argv"}
	}
	defer C.free(argv)

	cStrings := unsafe.Slice((**C.char)(argv), len(args))
	for i, arg := range args {
		cs := C.CString(arg)
		cStrings[i] = cs
		defer C.free(unsafe.Pointer(cs))
	}

	return w.check(C.bm_wand_exec(w.handle, C.int32_t(len(args)), (**C.char)(argv)))
}

func (w *Wand) EncodeBytes(format string) ([]byte, error) {
	cFmt := C.CString(format)
	defer C.free(unsafe.Pointer(cFmt))

	var outPtr *C.uint8_t
	var outLen C.uint64_t
	if err := w.check(C.bm_encode_bytes(w.handle, cFmt, &outPtr, &outLen)); err != nil {
		return nil, err
	}
	if outPtr == nil {
		return nil, nil
	}
	defer C.bm_bytes_free(outPtr)
	return C.GoBytes(unsafe.Pointer(outPtr), C.int(outLen)), nil
}

func (w *Wand) ImageCount() uint64 { return uint64(C.bm_image_count(w.handle)) }
func (w *Wand) Width() uint64      { return uint64(C.bm_width(w.handle)) }
func (w *Wand) Height() uint64     { return uint64(C.bm_height(w.handle)) }
func (w *Wand) Channels() uint64   { return uint64(C.bm_channels(w.handle)) }
func (w *Wand) Format() string     { return takeBMString(C.bm_format_dup(w.handle)) }

func run() error {
	abi := uint32(C.bm_abi_version())
	if abi != C.BM_ABI_VERSION {
		return fmt.Errorf("unexpected BloodMagick ABI version: got %d, want %d", abi, C.BM_ABI_VERSION)
	}
	fmt.Printf("libbloodmagick %s (ABI v%d)\n", Version(), abi)

	wand, err := NewWand()
	if err != nil {
		return err
	}
	defer wand.Close()

	// Load a user-supplied file if passed on the command line, otherwise generate a gradient.
	if len(os.Args) > 1 {
		if err := wand.LoadFile(os.Args[1]); err != nil {
			return err
		}
		fmt.Printf("loaded %s\n", os.Args[1])
	} else {
		if err := wand.SetOption("-size", "128x96"); err != nil {
			return err
		}
		if err := wand.LoadFile("gradient:crimson-navy"); err != nil {
			return err
		}
		fmt.Println("generated 128x96 gradient:crimson-navy")
	}

	fmtName := wand.Format()
	if fmtName == "" {
		fmtName = "none"
	}
	fmt.Printf("input: %dx%d, %d channels, format=%s\n", wand.Width(), wand.Height(), wand.Channels(), fmtName)

	// Apply direct transform calls.
	if err := wand.AutoOrient(); err != nil {
		return err
	}
	if err := wand.Strip(); err != nil {
		return err
	}
	if err := wand.ResizeGeometry("64x48>"); err != nil {
		return err
	}

	// Run a multi-step operator pipeline via bm_wand_exec.
	if err := wand.Exec("-unsharp", "0x1", "-flop"); err != nil {
		return err
	}

	// Set output quality and encode to WebP bytes in memory.
	if err := wand.SetQuality(85); err != nil {
		return err
	}
	webp, err := wand.EncodeBytes("webp")
	if err != nil {
		return err
	}
	fmt.Printf("encoded %d bytes of WebP\n", len(webp))

	// Round-trip the encoded bytes in a second wand to inspect the result.
	decoded, err := NewWand()
	if err != nil {
		return err
	}
	defer decoded.Close()

	if err := decoded.LoadBytes(webp, ""); err != nil {
		return err
	}
	fmt.Printf("decoded: %dx%d, format=%s\n", decoded.Width(), decoded.Height(), decoded.Format())

	// Demonstrate error reporting: invalid operator fails cleanly and preserves the wand's images.
	if err := wand.Exec("-not-an-operator"); err != nil {
		fmt.Printf("expected error caught cleanly: %v\n", err)
	} else {
		return fmt.Errorf("expected invalid operator to fail")
	}
	wand.ClearError()
	fmt.Printf("wand still holds %d image(s) (%dx%d) after failed operator\n",
		wand.ImageCount(), wand.Width(), wand.Height())

	return nil
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
