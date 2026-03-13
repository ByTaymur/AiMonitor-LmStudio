# AiMonitorLmStudio - v1.0.0

**ByTaymur** tarafından geliştirilen tamamen açık kaynaklı sistem ve LM Studio izleme aracı.

## Projenin Amacı
Bu proje, uzakta çalışan sunucuların (örneğin; GPU destekli Ubuntu makinelerin) performansını ve sıcaklık değerlerini takip etmeyi sağlayan basit ama etkili bir arayüz sunar. 

Temel özellikleri şunlardır:
- **Donanım İzleme:** Uzaktaki bilgisayar (sunucu) sağlıklı çalışıyor mu yoksa anormal bir durum mu var anında izleyebilirsiniz. GPU ve CPU kullanımı, sıcaklık ve VRAM bilgileri takip edilebilir.
- **LM Studio Yönetimi:** Arayüz üzerinden LM Studio modellerini kolayca yükleyip boşaltabilir, LM Studio işlemini (process) başlatıp durdurabilirsiniz.
- **Uzaktan Erişim Kolaylığı:** Tailscale gibi araçlar kullanarak veya yerel ağ üzerinden, uzaktaki ağlara bile VS Code üzerinden kolayca bağlanarak çalışmanıza olanak tanır.

## Kurulum
1. `AiMonitorLmStudio-1.0.0.vsix` eklentisini VS Code'a kurun.
2. Uzak sunucunuzda (Ubuntu/Linux) bulundurduğunuz projeye uygun `metrics_server.py` veya `ubuntu_metrics_server.py` dosyasını çalıştırın.
   - *Not:* Eğer bu `.py` dosyasını sunucuya **servis (systemd service)** olarak eklerseniz, arka planda otomatik ve sürekli olarak çalışmasını, çökerse yeniden başlamasını sağlayabilirsiniz. Kontrol tamamen bu serviste olacaktır.
3. VS Code üzerindeki LM Studio Monitor sekmesinden uzak sunucu IP'nizi (Varsayılan: `192.168.1.42`) ayarlayarak izlemeye başlayın!
