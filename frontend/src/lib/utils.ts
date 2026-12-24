/** Assemble les classes des primitives shadcn et résout les conflits Tailwind. */
import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

/** Combine les variantes conditionnelles et les classes fournies par l'appelant. */
export function cn(...inputs:ClassValue[]) {
  return twMerge(clsx(inputs))
}
