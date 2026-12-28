use std::env;
use std::ffi::{c_char, c_int, CStr, CString};
use std::fmt;
use std::process;
use std::ptr;
use std::slice;

#[allow(dead_code)]
mod ffi {
    use std::ffi::{c_char, c_int};

    pub const BM_ABI_VERSION: u32 = 1;

    pub const BM_OK: i32 = 0;
    pub const BM_ERR_INVALID_ARG: i32 = -1;
    pub const BM_ERR_DECODE: i32 = -2;
    pub const BM_ERR_ENCODE: i32 = -3;
    pub const BM_ERR_OP: i32 = -4;
    pub const BM_ERR_NO_IMAGE: i32 = -5;
    pub const BM_ERR_BUFFER_TOO_SMALL: i32 = -6;
    pub const BM_ERR_ALLOC: i32 = -7;
    pub const BM_ERR_IO: i32 = -8;

    pub type BmWand = u64;

    extern "C" {
        pub fn bm_abi_version() -> u32;
        pub fn bm_version() -> *const c_char;

        pub fn bm_bytes_free(ptr: *mut u8);
        pub fn bm_string_free(ptr: *mut c_char);

        pub fn bm_new() -> BmWand;
        pub fn bm_free(wand: BmWand);

        pub fn bm_last_error_dup(wand: BmWand) -> *mut c_char;
        pub fn bm_clear_error(wand: BmWand);

        pub fn bm_load_bytes(
            wand: BmWand,
            data: *const u8,
            len: u64,
            format_hint: *const c_char,
        ) -> i32;
        pub fn bm_load_file(wand: BmWand, path: *const c_char) -> i32;
        pub fn bm_encode_bytes(
            wand: BmWand,
            format: *const c_char,
            out_data: *mut *mut u8,
            out_len: *mut u64,
        ) -> i32;

        pub fn bm_image_count(wand: BmWand) -> u64;
        pub fn bm_width(wand: BmWand) -> u64;
        pub fn bm_height(wand: BmWand) -> u64;
        pub fn bm_channels(wand: BmWand) -> u64;
        pub fn bm_format_dup(wand: BmWand) -> *mut c_char;

        pub fn bm_set_quality(wand: BmWand, quality: u64) -> i32;
        pub fn bm_set_option(wand: BmWand, opt: *const c_char, value: *const c_char) -> i32;

        pub fn bm_resize_geometry(wand: BmWand, geometry: *const c_char) -> i32;
        pub fn bm_auto_orient(wand: BmWand) -> i32;
        pub fn bm_strip(wand: BmWand) -> i32;

        pub fn bm_wand_exec(wand: BmWand, argc: c_int, argv: *const *const c_char) -> i32;
    }
}

#[derive(Debug)]
struct Error {
    status: i32,
    message: String,
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "bloodmagick error (status {}): {}",
            self.status, self.message
        )
    }
}

impl std::error::Error for Error {}

/// Copies a BloodMagick-owned NUL-terminated C string into a `String` and frees it.
unsafe fn take_bm_string(ptr: *mut c_char) -> Option<String> {
    if ptr.is_null() {
        return None;
    }
    let s = CStr::from_ptr(ptr).to_string_lossy().into_owned();
    ffi::bm_string_free(ptr);
    Some(s)
}

fn to_cstring(s: &str) -> Result<CString, Error> {
    CString::new(s).map_err(|_| Error {
        status: ffi::BM_ERR_INVALID_ARG,
        message: "string contains interior NUL byte".to_owned(),
    })
}

fn version() -> String {
    // `bm_version` returns a statically allocated string; do not free it.
    unsafe {
        let ptr = ffi::bm_version();
        if ptr.is_null() {
            String::new()
        } else {
            CStr::from_ptr(ptr).to_string_lossy().into_owned()
        }
    }
}

struct Wand {
    handle: ffi::BmWand,
}

impl Wand {
    fn new() -> Result<Self, Error> {
        let handle = unsafe { ffi::bm_new() };
        if handle == 0 {
            return Err(Error {
                status: ffi::BM_ERR_ALLOC,
                message: "bm_new returned null handle".to_owned(),
            });
        }
        Ok(Self { handle })
    }

    fn last_error(&self) -> Option<String> {
        unsafe { take_bm_string(ffi::bm_last_error_dup(self.handle)) }
    }

    fn clear_error(&mut self) {
        unsafe { ffi::bm_clear_error(self.handle) };
    }

    fn check(&self, status: i32) -> Result<(), Error> {
        if status == ffi::BM_OK {
            Ok(())
        } else {
            Err(Error {
                status,
                message: self
                    .last_error()
                    .unwrap_or_else(|| "unknown error".to_owned()),
            })
        }
    }

    fn set_option(&mut self, opt: &str, value: &str) -> Result<(), Error> {
        let c_opt = to_cstring(opt)?;
        let c_val = to_cstring(value)?;
        let status = unsafe { ffi::bm_set_option(self.handle, c_opt.as_ptr(), c_val.as_ptr()) };
        self.check(status)
    }

    fn load_file(&mut self, path: &str) -> Result<(), Error> {
        let c_path = to_cstring(path)?;
        let status = unsafe { ffi::bm_load_file(self.handle, c_path.as_ptr()) };
        self.check(status)
    }

    fn load_bytes(&mut self, data: &[u8], format_hint: Option<&str>) -> Result<(), Error> {
        let c_hint = match format_hint {
            Some(h) => Some(to_cstring(h)?),
            None => None,
        };
        let ptr = if data.is_empty() {
            ptr::null()
        } else {
            data.as_ptr()
        };
        let hint_ptr = c_hint.as_ref().map_or(ptr::null(), |c| c.as_ptr());
        let status = unsafe { ffi::bm_load_bytes(self.handle, ptr, data.len() as u64, hint_ptr) };
        self.check(status)
    }

    fn auto_orient(&mut self) -> Result<(), Error> {
        let status = unsafe { ffi::bm_auto_orient(self.handle) };
        self.check(status)
    }

    fn strip(&mut self) -> Result<(), Error> {
        let status = unsafe { ffi::bm_strip(self.handle) };
        self.check(status)
    }

    fn resize_geometry(&mut self, geometry: &str) -> Result<(), Error> {
        let c_geom = to_cstring(geometry)?;
        let status = unsafe { ffi::bm_resize_geometry(self.handle, c_geom.as_ptr()) };
        self.check(status)
    }

    fn set_quality(&mut self, quality: u64) -> Result<(), Error> {
        let status = unsafe { ffi::bm_set_quality(self.handle, quality) };
        self.check(status)
    }

    fn exec(&mut self, args: &[&str]) -> Result<(), Error> {
        let c_args: Vec<CString> = args
            .iter()
            .map(|a| to_cstring(a))
            .collect::<Result<_, _>>()?;
        let ptrs: Vec<*const c_char> = c_args.iter().map(|c| c.as_ptr()).collect();
        let argv = if ptrs.is_empty() {
            ptr::null()
        } else {
            ptrs.as_ptr()
        };
        let status = unsafe { ffi::bm_wand_exec(self.handle, ptrs.len() as c_int, argv) };
        self.check(status)
    }

    fn encode_bytes(&self, format: &str) -> Result<Vec<u8>, Error> {
        let c_fmt = to_cstring(format)?;
        let mut out_ptr: *mut u8 = ptr::null_mut();
        let mut out_len: u64 = 0;
        let status = unsafe {
            ffi::bm_encode_bytes(self.handle, c_fmt.as_ptr(), &mut out_ptr, &mut out_len)
        };
        self.check(status)?;
        let bytes = if out_ptr.is_null() {
            Vec::new()
        } else {
            unsafe {
                let data = slice::from_raw_parts(out_ptr, out_len as usize).to_vec();
                ffi::bm_bytes_free(out_ptr);
                data
            }
        };
        Ok(bytes)
    }

    fn image_count(&self) -> u64 {
        unsafe { ffi::bm_image_count(self.handle) }
    }

    fn width(&self) -> u64 {
        unsafe { ffi::bm_width(self.handle) }
    }

    fn height(&self) -> u64 {
        unsafe { ffi::bm_height(self.handle) }
    }

    fn channels(&self) -> u64 {
        unsafe { ffi::bm_channels(self.handle) }
    }

    fn format(&self) -> Option<String> {
        unsafe { take_bm_string(ffi::bm_format_dup(self.handle)) }
    }
}

impl Drop for Wand {
    fn drop(&mut self) {
        unsafe { ffi::bm_free(self.handle) };
    }
}

fn run() -> Result<(), Error> {
    let abi = unsafe { ffi::bm_abi_version() };
    assert_eq!(
        abi,
        ffi::BM_ABI_VERSION,
        "unexpected BloodMagick ABI version"
    );
    println!("libbloodmagick {} (ABI v{})", version(), abi);

    let mut wand = Wand::new()?;

    // Load a user-supplied file if passed on the command line, otherwise generate a gradient.
    if let Some(input_path) = env::args().nth(1) {
        wand.load_file(&input_path)?;
        println!("loaded {}", input_path);
    } else {
        wand.set_option("-size", "128x96")?;
        wand.load_file("gradient:crimson-navy")?;
        println!("generated 128x96 gradient:crimson-navy");
    }

    println!(
        "input: {}x{}, {} channels, format={}",
        wand.width(),
        wand.height(),
        wand.channels(),
        wand.format().unwrap_or_else(|| "none".to_owned())
    );

    // Apply direct transform calls.
    wand.auto_orient()?;
    wand.strip()?;
    wand.resize_geometry("64x48>")?;

    // Run a multi-step operator pipeline via bm_wand_exec.
    wand.exec(&["-unsharp", "0x1", "-flop"])?;

    // Set output quality and encode to WebP bytes in memory.
    wand.set_quality(85)?;
    let webp = wand.encode_bytes("webp")?;
    println!("encoded {} bytes of WebP", webp.len());

    // Round-trip the encoded bytes in a second wand to inspect the result.
    let mut decoded = Wand::new()?;
    decoded.load_bytes(&webp, None)?;
    println!(
        "decoded: {}x{}, format={}",
        decoded.width(),
        decoded.height(),
        decoded.format().unwrap_or_else(|| "unknown".to_owned())
    );

    // Demonstrate error reporting: invalid operator fails cleanly and preserves the wand's images.
    match wand.exec(&["-not-an-operator"]) {
        Ok(()) => unreachable!("expected invalid operator to fail"),
        Err(err) => println!("expected error caught cleanly: {}", err),
    }
    wand.clear_error();
    println!(
        "wand still holds {} image(s) ({}x{}) after failed operator",
        wand.image_count(),
        wand.width(),
        wand.height()
    );

    Ok(())
}

fn main() {
    if let Err(err) = run() {
        eprintln!("{}", err);
        process::exit(1);
    }
}
