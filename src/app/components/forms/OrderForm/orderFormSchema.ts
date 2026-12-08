import {z} from "zod";
import {IClient} from "@/types/client";
import {IVehicle} from "@/types/vehicles";

export const MSG_CLIENT_REQUIRED = "Оберіть клієнта";
export const MSG_VEHICLE_REQUIRED = "Оберіть транспортний засіб";
export const MSG_NEGATIVE = "Значення не може бути від'ємним";

// empty number inputs are read as `null` (see `toNumberOrNull`), so `null` is a valid "no value"
const nonNegative = z.number({error: MSG_NEGATIVE}).min(0, MSG_NEGATIVE).nullable().optional();

const workSchema = z.object({
    name: z.string().optional(),
    price: nonNegative,
    employeeId: z.string().nullable().optional(),
    payoutId: z.string().nullable().optional(),
});

const materialSchema = z.object({
    name: z.string().optional(),
    price: nonNegative,
    count: nonNegative,
});

export const orderFormSchema = z.object({
    clientId: z.string().nullable().refine((v) => !!v, {message: MSG_CLIENT_REQUIRED}),
    client: z.custom<IClient | null>().optional(),
    vehicleId: z.string().nullable().refine((v) => !!v, {message: MSG_VEHICLE_REQUIRED}),
    vehicle: z.custom<IVehicle | null>().optional(),
    mileage: nonNegative,
    works: z.array(workSchema),
    materials: z.array(materialSchema),
});

export type OrderFormValues = z.infer<typeof orderFormSchema>;

/** `register` option: empty input -> null (keeps the "no value" payload the backend accepts) */
export const toNumberOrNull = (v: unknown): number | null => {
    if (v === '' || v === null || v === undefined) return null;
    const n = Number(v);
    return Number.isNaN(n) ? null : n;
};
