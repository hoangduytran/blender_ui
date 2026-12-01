# Giao diện tiếng Việt cho Blender

## Giới thiệu

Kho này cung cấp bản dịch giao diện tiếng Việt cho nhiều phiên bản Blender. Nếu bạn chỉ muốn cài bản dịch, hãy tải **`blender.mo`**. Tệp `vi.po` là bản nguồn dùng để đọc và chỉnh sửa bản dịch.

## Tải bản dịch theo phiên bản Blender

Xem số phiên bản trong **Help → About Blender** hoặc trên màn hình chào của Blender. Chọn đúng dòng bên dưới và lưu tệp với tên `blender.mo`.

| Phiên bản Blender | Thư mục người dùng thông thường | Tải bản dịch |
| --- | --- | --- |
| 2.79b | `2.79` | [Tải blender.mo](https://raw.githubusercontent.com/hoangduytran/blender_ui/main/2.79b/blender.mo) |
| 2.80 | `2.80` | [Tải blender.mo](https://raw.githubusercontent.com/hoangduytran/blender_ui/main/2.80/blender.mo) |
| 2.83 LTS | `2.83` | [Tải blender.mo](https://raw.githubusercontent.com/hoangduytran/blender_ui/main/2.83-LTS/blender.mo) |
| 2.93 LTS | `2.93` | [Tải blender.mo](https://raw.githubusercontent.com/hoangduytran/blender_ui/main/2.93-LTS/blender.mo) |
| 3.3 LTS | `3.3` | [Tải blender.mo](https://raw.githubusercontent.com/hoangduytran/blender_ui/main/3.3-LTS/blender.mo) |
| 3.6 LTS | `3.6` | [Tải blender.mo](https://raw.githubusercontent.com/hoangduytran/blender_ui/main/3.6-LTS/blender.mo) |
| 4.2 LTS | `4.2` | [Tải blender.mo](https://raw.githubusercontent.com/hoangduytran/blender_ui/main/4.2-LTS/blender.mo) |
| 4.5 LTS | `4.5` | [Tải blender.mo](https://raw.githubusercontent.com/hoangduytran/blender_ui/main/4.5-LTS/blender.mo) |
| 5.2 | `5.2` | [Tải blender.mo](https://raw.githubusercontent.com/hoangduytran/blender_ui/main/5.2/blender.mo) |
| 5.3 | `5.3` | [Tải blender.mo](https://raw.githubusercontent.com/hoangduytran/blender_ui/main/5.3/blender.mo) |
| 5.4 Alpha | `5.4` | [Tải blender.mo](https://raw.githubusercontent.com/hoangduytran/blender_ui/main/5.4/blender.mo) · [Tải vi.po](https://raw.githubusercontent.com/hoangduytran/blender_ui/main/5.4/vi.po) |

Dùng tên thư mục phiên bản mà chính Blender đang chạy trả về. Ví dụ, 3.6.9 dùng `3.6` và 2.79b dùng `2.79`. Với bản thử nghiệm hoặc khi dùng cấu hình lưu động, mở **Python Console** trong Blender bằng **Shift+F4** rồi chạy:

```python
import bpy; print(bpy.utils.resource_path('USER'))
```

## Cách cài nhanh nhất

Blender tìm thư mục `datafiles/locale` của người dùng trước thư mục đi kèm ứng dụng. Thư mục được chọn cũng cung cấp tệp `languages`, tức danh sách ngôn ngữ trong Preferences. Nếu bạn chỉ tạo thư mục chứa MO mà thiếu `languages`, danh sách có thể bị trống.

1. Chạy Blender một lần, chấp nhận cấu hình mặc định, vào cảnh mặc định trong không gian làm việc **Layout**, rồi thoát Blender. Với Blender 2.79b, vào thẳng cảnh mặc định. Lần chạy đầu thường tạo thư mục người dùng theo phiên bản. Trên macOS, thư mục này nằm tại `~/Library/Application Support/Blender/<phiên_bản>/`. Xem đường dẫn Windows và Linux ở các mục bên dưới. Nếu `config` hoặc `scripts` chưa xuất hiện, bạn vẫn có thể tiếp tục.
2. Trong thư mục **cài đặt** của đúng phiên bản Blender, tìm và sao chép **toàn bộ thư mục `datafiles`**, bao gồm các thư mục ngôn ngữ khác và tệp `locale/languages`. Dán `datafiles` vào thư mục phiên bản của người dùng, ngang hàng với `config` và `scripts`. Nếu đã có `datafiles` của riêng bạn, sao lưu trước khi gộp để giữ các tùy chỉnh.
3. Trong bản sao của người dùng, mở `datafiles/locale/vi/LC_MESSAGES`. Tạo thư mục con nếu thiếu, sao lưu `blender.mo` cũ nếu có, rồi thay bằng `blender.mo` tải từ bảng trên. Mở lại Blender và làm theo mục [Kích hoạt tiếng Việt trong Blender](#kích-hoạt-tiếng-việt-trong-blender). Tên ngôn ngữ trong Blender là `vi_VN`, còn tên thư mục chứa MO là `vi`.
4. **Tùy chọn:** Tải [tiện ích chuyển đổi tiếng Anh ↔ tiếng Việt](https://github.com/hoangduytran/blender-language-switcher/blob/main/dist/switch_language-1.0.3-support_legacy.zip) và cài tệp ZIP từ mục **Add-ons** trong Preferences. Tiện ích giúp chuyển nhanh giữa hai ngôn ngữ.

## Cài đặt trên Windows

1. Mở **File Explorer**, dán `%APPDATA%\Blender Foundation\Blender\3.6` vào thanh địa chỉ rồi nhấn **Enter**. Thay `3.6` bằng thư mục phiên bản của bạn. Nếu thư mục chưa tồn tại, mở thư mục cha rồi tạo các thư mục còn thiếu.
2. Thư mục `datafiles` đi kèm thường nằm tại `C:\Program Files\Blender Foundation\Blender 3.6\3.6\datafiles`. Nếu dùng bản ZIP, tìm `3.6\datafiles` bên cạnh `blender.exe`. Sao chép theo mục cài nhanh ở trên.
3. Đặt tệp đã tải vào:

```text
%APPDATA%\Blender Foundation\Blender\3.6\datafiles\locale\vi\LC_MESSAGES\blender.mo
```

## Cài đặt trên Linux

Nếu có `XDG_CONFIG_HOME`, Blender dùng `$XDG_CONFIG_HOME/blender/<phiên_bản>/`. Nếu không, Blender thường dùng `~/.config/blender/<phiên_bản>/`. Tìm thư mục `3.6/datafiles` trong bản giải nén hoặc dưới `/usr/share/blender` với bản do hệ điều hành cung cấp.

Ví dụ cho Blender 3.6, sau khi sao chép `datafiles` theo mục cài nhanh và sao lưu MO cũ:

```sh
locale_dir="${XDG_CONFIG_HOME:-$HOME/.config}/blender/3.6/datafiles/locale"
mkdir -p "$locale_dir/vi/LC_MESSAGES"
cp "$HOME/Downloads/blender.mo" "$locale_dir/vi/LC_MESSAGES/blender.mo"
```

Thay đường dẫn `Downloads` nếu trình duyệt lưu tệp ở nơi khác.

## Cài đặt trên macOS

1. Trong **Finder**, chọn **Go → Go to Folder** (**Shift+Command+G**) rồi nhập `~/Library/Application Support/Blender/3.6/`. Nếu thư mục chưa có, mở thư mục cha và tạo các thư mục còn thiếu.
2. Bấm phải vào **Blender.app**, chọn **Show Package Contents**, rồi tìm `Contents/Resources/3.6/datafiles`. Sao chép toàn bộ `datafiles` ra thư mục người dùng đã mở ở bước 1.
3. Đặt tệp tải về tại:

```text
~/Library/Application Support/Blender/3.6/datafiles/locale/vi/LC_MESSAGES/blender.mo
```

## Kích hoạt tiếng Việt trong Blender

- **Blender 2.80 trở lên:** Mở **Edit → Preferences → Interface**. Trong **Translation**, chọn **Vietnamese (Tiếng Việt)** ở **Language**, rồi bật **Interface** và, nếu muốn, **Tooltips**. Tên và vị trí tùy chọn có thể hơi khác giữa các phiên bản.
- **Blender 2.79b:** Mở **File → User Preferences → System**. Bật **International Fonts**, chọn **Vietnamese (tiếng Việt)** rồi bật **Interface** và **Tooltips** theo nhu cầu. Dùng **Save User Settings** nếu muốn giữ lựa chọn sau khi thoát.

## Gỡ bỏ hoặc khôi phục bản dịch mặc định

Thoát Blender trước khi đổi tệp. Xóa hoặc đổi tên đúng tệp `vi/LC_MESSAGES/blender.mo` tùy chỉnh mà bạn đã chép vào thư mục người dùng. Khôi phục bản sao lưu nếu trước đó đã có tệp ở vị trí này. Nếu đã sao chép cả bộ `locale`, bạn cũng có thể chép lại riêng `blender.mo` tiếng Việt từ bộ cài cùng phiên bản. Mở lại Blender. Giữ nguyên các tệp ngôn ngữ khác.

## Dành cho người đóng góp

Cài **GNU gettext** để có lệnh `msgfmt` trong `PATH`. Ví dụ, dùng `brew install gettext` trên macOS, gói `gettext` trên Debian/Ubuntu hoặc gói gettext của MSYS2 trên Windows.

```sh
python3 scripts/compile_translations.py
python3 scripts/compile_translations.py --check
python3 -m unittest discover -s tests
```

Script tìm các thư mục phiên bản ở cấp gốc tính từ vị trí của chính nó. Bản dựng dùng `msgfmt --check --statistics` và chỉ thay thế tệp MO sau khi kiểm tra thành công. `--check` biên dịch vào thư mục tạm rồi so sánh từng byte với tệp MO hiện có.

Các tư liệu đối chiếu riêng cho 3.3 LTS nằm trong [thư mục bổ sung](supplemental/3.3-LTS/addendum).

## Nguồn tham khảo

- [Cấu trúc thư mục Blender](https://docs.blender.org/manual/en/latest/advanced/blender_directory_layout.html)
- [Tùy chọn giao diện và dịch thuật](https://docs.blender.org/manual/en/latest/editors/preferences/interface.html)
- [Mã nguồn chọn thư mục dữ liệu](https://projects.blender.org/blender/blender/src/branch/main/source/blender/blenkernel/intern/appdir.cc) và [mã nguồn nạp ngôn ngữ](https://projects.blender.org/blender/blender/src/branch/main/source/blender/blentranslation/intern/blt_lang.cc)
