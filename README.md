# G Tube Patches

Bundle patch untuk [G Tube](https://github.com/geeenzee/G-Tube): **332 patch** (bundle 1.0.11)
untuk **YouTube, YouTube Music, dan Reddit**, dengan delta khas G:

- **SponsorBlock mati secara bawaan** — tidak ada segmen yang di-skip kecuali
  kamu menghidupkannya sendiri di pengaturan aplikasi hasil patch.
- **Branding G Tube** — nama, ikon, dan splash bawaan G Tube untuk YouTube
  hasil patch.
- **Sinkron G MicroG** — vendor `app.gtube`: aplikasi hasil patch berpasangan
  dengan [G MicroG](https://github.com/geeenzee/G-Tube/releases/download/g-microg-8.0.1/G-MicroG-8.0.1.apk)
  (`app.gtube.android.gms`), mengenalinya sebagai MicroG resmi, dan prompt
  download MicroG langsung membuka release G MicroG. Token stream lokal
  secara bawaan.
- **Sinkron otomatis dari upstream** — workflow harian memeriksa rilis
  upstream terbaru; kalau patch upstream butuh versi patcher lebih baru dari
  yang dibawa G Tube, sinkronisasi berhenti dan G Tube diperbarui dulu.
  Hasil sinkronisasi selalu berupa draft yang ditinjau sebelum diterbitkan.

## Cara pakai

Kebanyakan pengguna **tidak perlu** mengunduh apa pun dari repo ini — bundle
patch sudah termasuk di dalam APK G Tube. Download G Tube dari halaman
[Releases repo G-Tube](https://github.com/geeenzee/G-Tube/releases), pilih
aplikasi, tap Patch, selesai.

Kalau kamu mau menambahkan bundle ini sebagai source sendiri di G Tube
(mode expert), tambahkan repo ini lewat menu **Sources** di aplikasi.

## Kredit & lisensi

Fork dari [Morphe Patches](https://github.com/MorpheApp/morphe-patches)
(base v2.8.0), dirawat untuk G Tube. Morphe Patches sendiri dibangun di atas
karya [ReVanced](https://github.com/ReVanced). Terima kasih kepada kedua
proyek dan para kontributornya.

Lisensi GPL-3.0 dengan ketentuan tambahan GPL section 7 — lihat
[LICENSE](LICENSE) dan NOTICE. Repo ini tidak berafiliasi dengan YouTube,
Google, Reddit, atau Morphe.
