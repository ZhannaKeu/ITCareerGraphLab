import { createContext, useCallback, useContext, useMemo, useRef, useState, useSyncExternalStore } from 'react'
import type { Dispatch, ReactNode, SetStateAction } from 'react'
import { useIsMutating, useMutation, useMutationState } from '@tanstack/react-query'
import type { UseMutationOptions } from '@tanstack/react-query'
class ExperimentStore {
 values=new Map<string,unknown>()
 listeners=new Set<()=>void>()
 subscribe=(listener:()=>void)=>{this.listeners.add(listener);return ()=>{this.listeners.delete(listener)}}
 set(key:string,value:unknown){this.values.set(key,value);for(const listener of this.listeners)listener()}
}
const Context=createContext<ExperimentStore|null>(null)
const noSubscribe=()=>()=>{}
export function ExperimentStateProvider({children}:{children:ReactNode}){
 const ref=useRef<ExperimentStore|null>(null);ref.current??=new ExperimentStore()
 return <Context.Provider value={ref.current}>{children}</Context.Provider>
}
export function useExperimentState<T>(scope:string,field:string):[T|undefined,Dispatch<SetStateAction<T|undefined>>]
export function useExperimentState<T>(scope:string,field:string,initial:T|(()=>T)):[T,Dispatch<SetStateAction<T>>]
export function useExperimentState<T>(scope:string,field:string,initial?:T|(()=>T)){
 const store=useContext(Context),key=JSON.stringify([scope,field])
 const defaultValue=useMemo(()=>typeof initial==='function'?(initial as ()=>T)():initial,[key])
 const [local,setLocal]=useState(defaultValue)
 const snapshot=useCallback(()=>store?(store.values.has(key)?store.values.get(key) as T:defaultValue):local,[store,key,local,defaultValue])
 const value=useSyncExternalStore(store?.subscribe??noSubscribe,snapshot,snapshot)
 const setValue=useCallback((action:SetStateAction<T|undefined>)=>{
  if(!store){setLocal(action);return}
  const previous=store.values.has(key)?store.values.get(key) as T:defaultValue
  const next=typeof action==='function'?(action as (v:T|undefined)=>T|undefined)(previous):action
  if(Object.is(previous,next))return
  store.set(key,next)
 },[store,key,defaultValue])
 return [value,setValue]
}
/** Track in-flight requests even if their panel unmounts while navigating. */
export function useExperimentMutation<TData=unknown,TVariables=void>(key:readonly unknown[],options:UseMutationOptions<TData,Error,TVariables>){
 const mutationKey=['experiment-workspace',...key]
 const mutation=useMutation({...options,mutationKey})
 const pending=useIsMutating({mutationKey})>0
 const errors=useMutationState({filters:{mutationKey},select:m=>m.state.error as Error|null})
 return {...mutation,isPending:pending,error:mutation.error??errors.at(-1)??null}
}
export type ExperimentView='setup'|'results'|'combined'
export function ExperimentControls({view='combined',children}:{view?:ExperimentView;children:ReactNode}){
 return <details className="experiment-controls" open={view!=='results'}><summary>Параметры и сохранённые запуски</summary>{children}</details>
}
