export interface PublicVehicleHistory {
    service: { name: string; phone: string; address: string; logo: string };
    vehicle: { brand: string; model: string; year: string; plate: string; vin: string; mileage: number | null };
    orders: {
        id: string;
        date: string | null;
        mileage: number | null;
        works: { name: string; price: number }[];
        materials: { name: string; count: number; price: number }[];
        worksTotal: number;
        materialsTotal: number;
    }[];
}

// Публічні дані віддає Django (без даних клієнта і співробітників).
export async function getPublicVehicleHistory(token: string): Promise<PublicVehicleHistory | null> {
    if (!/^[a-f0-9]{32}$/.test(token)) return null;

    const backendUrl = process.env.BACKEND_URL || "http://localhost:8000";
    const res = await fetch(`${backendUrl}/api/public/share/${token}`, {cache: "no-store"});

    if (res.status === 404) return null;
    if (!res.ok) throw new Error(`Public share request failed: ${res.status}`);

    return res.json();
}
