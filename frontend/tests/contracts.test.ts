/** Contrats des saisies de revue. */
import {describe, expect, it} from 'vitest'
import {parseFields} from '../src/features/Review'

describe('revue',()=>{
  it('préserve les valeurs décimales et les champs absents',()=>{
    expect(parseFields({total:'32.40',supplier:'  ',skills:'Python\nSQL',items:'[{"amount":"2.25"}]'}))
      .toEqual({total:'32.40',supplier:null,skills:['Python','SQL'],items:[{amount:'2.25'}]})
  })
  it('signale un JSON d’articles invalide',()=>{
    expect(()=>parseFields({items:'['})).toThrow()
  })
})
