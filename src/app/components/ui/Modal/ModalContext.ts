import {createContext} from "react";

export interface ModalContextValue {
    /** id of the modal in the store */
    id?: string;
    /** position in the stack (0 = bottom); used for z-index */
    index: number;
    /** only the top-most modal reacts to Escape and traps focus */
    isTop: boolean;
}

export const ModalContext = createContext<ModalContextValue>({index: 0, isTop: true});
