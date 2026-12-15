import { demoWarranty } from './catalog-specs.mjs';

export const accessories = [
  {
    "id": "MM-HW-SE4",
    "name": "HUAWEI FreeBuds SE 4 ANC",
    "brand": "Huawei",
    "category": "Tai nghe",
    "price": 1190000,
    "stock": 18,
    "image": "tai-nghe-bluetooth-huawei-freebuds-se4.webp",
    "variant": "Nhét tai",
    "description": "HUAWEI FreeBuds SE 4 ANC kết nối không dây, kiểu nhét tai. Thời lượng nghe tối đa 10 giờ, 50 giờ cùng hộp khi tắt anc.",
    "specs": {
      "Kiểu đeo": "Nhét tai",
      "Kết nối": "Bluetooth 5.4",
      "Chống ồn": "ANC",
      "Thời lượng nghe": "Tối đa 10 giờ, 50 giờ cùng hộp khi tắt ANC"
    }
  },
  {
    "id": "MM-RB6",
    "name": "Xiaomi Redmi Buds 6",
    "brand": "Xiaomi",
    "category": "Tai nghe",
    "price": 990000,
    "stock": 25,
    "image": "tai-nghe-bluetooth-xiaomi-redmi-buds-6.webp",
    "variant": "Nhét tai",
    "description": "Xiaomi Redmi Buds 6 kết nối không dây, kiểu nhét tai. Thời lượng nghe tối đa 10 giờ, 42 giờ cùng hộp khi tắt anc.",
    "specs": {
      "Kiểu đeo": "Nhét tai",
      "Kết nối": "Bluetooth",
      "Chống ồn": "ANC",
      "Thời lượng nghe": "Tối đa 10 giờ, 42 giờ cùng hộp khi tắt ANC"
    }
  },
  {
    "id": "MM-CH520",
    "name": "Sony WH-CH520",
    "brand": "Sony",
    "category": "Tai nghe",
    "price": 1090000,
    "stock": 15,
    "image": "tai-nghe-chup-tai-sony-wh-ch520.webp",
    "variant": "Áp tai (on-ear)",
    "description": "Sony WH-CH520 kết nối không dây, kiểu áp tai (on-ear). Thời lượng nghe tối đa 50 giờ.",
    "specs": {
      "Kiểu đeo": "Áp tai (on-ear)",
      "Kết nối": "Bluetooth 5.2",
      "Chống ồn": "Cách âm thụ động",
      "Thời lượng nghe": "Tối đa 50 giờ"
    }
  },
  {
    "id": "MM-A1695",
    "name": "Anker A1695 25.000 mAh 165 W",
    "brand": "Anker",
    "category": "Sạc dự phòng",
    "price": 1990000,
    "stock": 12,
    "image": "sac-du-phong-anker-a1695-25000mah-165w.webp",
    "variant": "25.000 mAh",
    "description": "Pin sạc 25.000 mAh, công suất đầu ra tổng tối đa 165 w.",
    "specs": {
      "Dung lượng pin": "25.000 mAh",
      "Công suất đầu ra": "Tổng tối đa 165 W",
      "Cổng sạc": "USB-C, USB-A và hai cáp USB-C tích hợp"
    }
  },
  {
    "id": "MM-BEL20",
    "name": "Belkin Pocket Power 20.000 mAh 65 W",
    "brand": "Belkin",
    "category": "Sạc dự phòng",
    "price": 1490000,
    "stock": 16,
    "image": "sac-du-phong-belkin-polymer-pocket-power-20000mah-65w.webp",
    "variant": "20.000 mAh",
    "description": "Pin sạc 20.000 mAh, công suất đầu ra tối đa 65 w.",
    "specs": {
      "Dung lượng pin": "20.000 mAh",
      "Công suất đầu ra": "Tối đa 65 W",
      "Cổng sạc": "USB-C"
    }
  }
];

export function installAccessoryCatalog(db) {
  if (!db.prepare('PRAGMA table_info(products)').all().some(row => row.name === 'category')) {
    db.exec("ALTER TABLE products ADD COLUMN category TEXT NOT NULL DEFAULT 'Điện thoại'");
  }
  if (!db.prepare("INSERT OR IGNORE INTO local_config VALUES ('accessory-catalog-v1','1')").run().changes) return;
  const insert = db.prepare("INSERT INTO products(id,name,brand,category,variant,price,old_price,stock,image,badge,description,specs) VALUES (?,?,?,?,?,?,0,?,?,'',?,?)");
  for (const p of accessories) {
    insert.run(p.id,p.name,p.brand,p.category,p.variant,p.price,p.stock,p.image,p.description,
      JSON.stringify({ ...p.specs, 'Bảo hành': demoWarranty }));
  }
}
