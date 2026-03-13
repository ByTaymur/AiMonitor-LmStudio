# LM Studio Remote System Monitor

Uzaktaki bir Ubuntu/ROCm sisteminin donanım durumunu (GPU, VRAM, Sıcaklık, Güç) ve LM Studio API üzerinden aktif yüklenen modelleri izlemek için VS Code eklentisi.

## Özellikler

- **Canlı Grafik:** GPU Activity, Temperature, Power ve VRAM kullanımını Cockpit/Corectrl tarzı canlı grafik üzerinde izleyin.
- **Detaylı GPU Monitör:** Fan hızı, Voltaj, Junction/Memory sıcaklıkları ve saat hızları.
- **Uzak Bağlantı:** Uzak makine IP adresini girerek anında bağlanın.
- **Model Takibi:** LM Studio üzerinde yüklü olan modelleri ve teknik özelliklerini görün.
- **Otomatik Başlatma:** Ubuntu'da LM Studio AppImage dosyalarını otomatik bulup başlatır.
- **Uyumluluk Rehberi:** ROCm / Ubuntu için GGUF model uyumluluk veritabanı.

## Kurulum

1. Eklentiyi (.vsix) VS Code'a yükleyin.
2. Uzak Ubuntu makinenizde `python3 ubuntu_metrics_server.py` dosyasını çalıştırın.
   - **Not:** LM Studio AppImage dosyaları otomatik olarak bulunur ve başlatılır.
   - LM Studio yolunu manuel ayarlamak için: `~/Applications/LM-Studio*.AppImage`
3. VS Code yan panelindeki "LM Studio Monitor" kısmına uzak IP'yi girip **Bağlan**'a basın.

## LM Studio'nun Bulunamaması Durumunda

Eğer LM Studio otomatik olarak bulunamazsa:

```bash
# LM Studio'yı manuel başlatın:
curl -X POST http://localhost:8000/lms-start

# Veya terminalden:
~/Applications/LM-Studio*.AppImage --no-sandbox &
```

---

RX 7900 XTX / ROCm / Ubuntu sistemleri için optimize edilmiştir.
